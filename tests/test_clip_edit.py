import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from sea.clip_edit import preview, export, refine, contiguous_padding
from sea.video_understanding import source_revision
from sea.engine import probe, audio_features


class ClipEditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root=Path(tmp.name).resolve()
        cls.p=cls.root/'demo.avi'
        subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'examples'/'make_demo.py'),str(cls.p)],check=True,timeout=30)
        cls.out=cls.root/'exports'
        cls.out.mkdir()

    def test_quiet_padding_does_not_cross_active_bin(self):
        # 100 ms quiet, 20 ms active, 100 ms quiet.
        samples=np.r_[np.zeros(1600),np.ones(320)*.5,np.zeros(1600)]
        self.assertAlmostEqual(contiguous_padding(samples,0.,.22,'before'),.10)
        self.assertAlmostEqual(contiguous_padding(samples,0.,0.,'after'),.10)
        self.assertEqual(contiguous_padding(samples,0.,.5,'before'),0.)

    def test_real_preview_and_export(self):
        rev=source_revision(self.p)
        spans=[{'start_s':2.,'end_s':4.,'complete_start':True,'complete_end':True,'text':'Example.'}]
        report,data=preview(self.p,2.,4.,spans,rev)
        self.assertEqual(report['boundary_status'],'transcript_candidate')
        self.assertLessEqual(report['start_s'],2.)
        self.assertGreaterEqual(report['end_s'],4.)
        self.assertGreater(report['padding_before_s'],.1)
        self.assertGreater(report['padding_after_s'],.1)
        self.assertLessEqual(report['padding_before_s'],.25)
        with Image.open(io.BytesIO(data)) as im:
            self.assertLessEqual(im.width,672)
            self.assertEqual(im.height,150)
        with patch.dict(os.environ,{'SEA_EXPORT_DIR':str(self.out)}):
            with self.assertRaises(ValueError):
                export(self.p,2,4,'test.mp4',rev,False,True)
            with self.assertRaises(ValueError):
                export(self.p,2,4,'test.mp4',rev,True,False)
            with self.assertRaises(ValueError):
                export(self.p,2,4,'../test.mp4',rev,True,True)
            result=export(self.p,2,4,'test.mp4',rev,True,True)
            dest=self.out/'test.mp4'
            self.assertTrue(dest.is_file())
            self.assertAlmostEqual(result['actual_duration_s'],2.,delta=.5)
            self.assertEqual({s['codec_name'] for s in probe(dest)['streams']},{'h264','aac'})
            _,bins=audio_features(dest,0,1)
            self.assertTrue(any(not b['low_level'] for b in bins))
            old=dest.read_bytes()
            with self.assertRaises(FileExistsError):
                export(self.p,2,4,'test.mp4',rev,True,True)
            self.assertEqual(dest.read_bytes(),old)
            self.assertEqual(source_revision(self.p),rev)

    def test_boundary_flags_and_adjacent_sentence_limits(self):
        spans=[{'start_s':a,'end_s':b,'complete_start':cs,'complete_end':ce,'text':'Example.'}
               for a,b,cs,ce in [(0.,1.9,True,True),(2.,4.,True,True),(4.08,5.,True,True)]]
        with patch('sea.clip_edit.source_revision',return_value='r'), \
             patch('sea.clip_edit.audio_samples',side_effect=lambda p,a,b:np.zeros(round((b-a)*16000))):
            r=refine(self.p,'r',{'duration_s':6.,'audio':True},2.,4.,spans)
            self.assertGreaterEqual(r['start_s'],1.9)
            self.assertLessEqual(r['end_s'],4.08)
            spans[1]['complete_end']=False
            with self.assertRaises(ValueError):
                refine(self.p,'r',{'duration_s':6.,'audio':True},2.,4.,spans)
            r=refine(self.p,'r',{'duration_s':6.,'audio':True},2.,4.)
            self.assertEqual(r['boundary_status'],'speech_unverified')
            self.assertEqual(r['start_s'],2.)
            self.assertEqual(r['end_s'],4.)
