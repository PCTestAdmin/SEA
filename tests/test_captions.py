import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from sea.captions import build_srt,captions,timestamp


def spans():
    return [{'start_s':10.25,'end_s':12.,'complete_start':True,'complete_end':True,'text':'Guten Morgen!'},
            {'start_s':12.5,'end_s':14.2,'complete_start':True,'complete_end':True,'text':'Das ist neu.'}]


class CaptionTests(unittest.TestCase):
    def test_clip_relative_multilingual(self):
        rows=[(r['start_s'],r['end_s'],True,True,r['text']) for r in spans()]
        cues,srt=build_srt(rows,10.,15.)
        self.assertEqual(len(cues),2)
        self.assertIn('00:00:00,250 --> 00:00:02,000',srt)
        self.assertIn('00:00:02,500 --> 00:00:04,200',srt)
        self.assertIn('Guten Morgen!',srt)
        self.assertEqual(timestamp(3661002),'01:01:01,002')
        with self.assertRaises(ValueError):
            build_srt(rows,11.,15.)
        with self.assertRaises(ValueError):
            build_srt([(10.,12.,False,True,'fragment')],10.,15.)

    def test_readability_and_untrusted_format(self):
        cues,srt=build_srt([(0.,1.,True,True,'<b>Text</b> '+('lange Zeile '*20))],0.,2.)
        self.assertTrue(cues[0]['review'])
        self.assertNotIn('<',srt)
        with self.assertRaises(ValueError):
            build_srt([(0.,1.,True,True,'00:00 --> 00:01')],0.,2.)

    def test_preview_and_exclusive_export(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ,{'SEA_EXPORT_DIR':str(Path(tmp).resolve())}), \
             patch('sea.captions.source',return_value=('r',{'duration_s':20.,'audio':True})), \
             patch('sea.captions.source_revision',return_value='r'):
            p=Path('demo.mp4')
            preview=captions(p,10.,15.,spans())
            self.assertEqual(preview['status'],'preview')
            self.assertEqual(list(Path(tmp).iterdir()),[])
            for name,rev,confirm,review in [('x.srt','r',False,True),('x.srt','r',True,False),
                                             ('../x.srt','r',True,True),('x.srt',None,True,True)]:
                with self.assertRaises(ValueError):
                    captions(p,10.,15.,spans(),rev,name,confirm,review)
            result=captions(p,10.,15.,spans(),'r','clip.srt',True,True)
            self.assertEqual(result['status'],'exported')
            dest=Path(tmp)/'clip.srt'
            self.assertEqual(dest.read_text(encoding='utf-8'),preview['srt'])
            with self.assertRaises(FileExistsError):
                captions(p,10.,15.,spans(),'r','clip.srt',True,True)
