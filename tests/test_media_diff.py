import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from sea.media_diff import compare,visual_compare,audio_compare


class MediaDiffTests(unittest.TestCase):
    def test_small_visual_change_and_missing_samples(self):
        a=np.zeros((4,10,20,3),dtype=np.uint8)
        b=a[:3].copy()
        b[1:3,2:4,3:8]=255
        r=visual_compare(a,b,4,.01)
        self.assertEqual(r['status'],'partial')
        self.assertEqual(r['changed_tick_ranges'],[[1,3]])
        self.assertEqual(r['unknown_tick_ranges'],[[3,4]])
        self.assertEqual(r['peak']['box'],[.15,.2,.4,.4])

    def test_audio_unknown_is_not_silence(self):
        a=np.zeros(24000)
        b=np.r_[np.zeros(8000),np.ones(8000)*.1]
        r=audio_compare(a,b,1.5,.015)
        self.assertEqual(r['status'],'partial')
        self.assertEqual(r['changed_bin_ranges'],[[1,2]])
        self.assertEqual(r['unknown_bin_ranges'],[[2,3]])
        self.assertAlmostEqual(r['peak_level_difference']['level_delta'],.1)

    def test_real_avi_identity_and_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()/'demo.avi'
            subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'examples'/'make_demo.py'),str(p)],check=True,timeout=30)
            r,sheet=compare(p,p)
            self.assertIsNone(sheet)
            self.assertEqual(r['visual']['status'],'sampled')
            self.assertEqual(r['visual']['changed_sample_count'],0)
            self.assertEqual(r['audio']['changed_bin_count'],0)
            r,sheet=compare(p,p,start_b=2.,sample_index=0)
            self.assertEqual(r['visual']['changed_tick_ranges'],[[0,8]])
            self.assertEqual(r['unpaired_tail_a_s'],2.)
            self.assertEqual(r['audio']['changed_bin_ranges'],[[0,8]])
            self.assertEqual(r['review']['time_b_s'],2.)
            self.assertEqual(r['review']['changed_fraction'],1.)
            with Image.open(io.BytesIO(sheet)) as im:
                self.assertEqual(im.size,(1344,278))
            with self.assertRaises(ValueError):
                compare(p,p,expected_a='stale')
            with self.assertRaises(ValueError):
                compare(p,p,start_b=6.)

    def test_pagination_and_stream_mismatch(self):
        p,q=Path('a.mp4'),Path('b.mp4')
        ma={'duration_s':25.,'video':True,'audio':False}
        mb={'duration_s':20.,'video':True,'audio':True}
        with patch('sea.media_diff.metadata',side_effect=[('a',ma),('b',mb)]), \
             patch('sea.media_diff.source_revision',side_effect=['a','b']), \
             patch('sea.media_diff.sample_frames',return_value=np.zeros((24,10,20,3),dtype=np.uint8)):
            r,_=compare(p,q)
            self.assertEqual(r['next_cursor'],1)
            self.assertEqual(r['unpaired_tail_a_s'],5.)
            self.assertEqual(r['audio']['status'],'stream_mismatch')
        with patch('sea.media_diff.metadata',side_effect=[('a',ma),('b',mb)]), \
             patch('sea.media_diff.source_revision',side_effect=['a','b']), \
             patch('sea.media_diff.sample_frames',side_effect=RuntimeError('decode')):
            r,_=compare(p,q,cursor=1)
            self.assertEqual(r['comparison_range_s'],[12,20.])
            self.assertIsNone(r['next_cursor'])
            self.assertEqual(r['visual']['status'],'unavailable_or_failed')
            self.assertEqual(r['visual']['unknown_tick_ranges'],[[0,16]])
