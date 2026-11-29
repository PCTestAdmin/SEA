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
from sea.adaptive_frames import select_frames, adaptive_sheet


class AdaptiveFrameTests(unittest.TestCase):
    def test_static_and_single_frame(self):
        frames=np.zeros((48,12,16,3),dtype=np.uint8)
        r=select_frames(frames,4)
        self.assertEqual(r['indices'],[0,47])
        self.assertEqual(r['cut_ticks'],[])
        self.assertEqual(r['max_selected_gap_s'],11.75)
        self.assertEqual(select_frames(frames[:1],4)['indices'],[0])

    def test_cut_pairs_and_dense_budget(self):
        frames=np.zeros((24,12,16,3),dtype=np.uint8)
        frames[8:16]=255
        r=select_frames(frames,4,6)
        self.assertEqual(r['indices'],[0,7,8,15,16,23])
        self.assertEqual(r['paired_cut_ticks'],[8,16])
        self.assertEqual(r['unpaired_cut_ticks'],[])
        frames[::2]=255
        frames[1::2]=0
        r=select_frames(frames,4,4)
        self.assertLessEqual(len(r['indices']),4)
        self.assertEqual(r['cut_ticks'],list(range(1,24)))
        self.assertEqual(sorted(r['paired_cut_ticks']+r['unpaired_cut_ticks']),r['cut_ticks'])
        self.assertEqual(r,select_frames(frames,4,4))
        with self.assertRaises(ValueError):
            select_frames(frames,4,9)

    def test_local_motion(self):
        frames=np.zeros((8,20,20,3),dtype=np.uint8)
        frames[3:,:5,:5]=255
        r=select_frames(frames,4)
        self.assertIn(3,r['indices'])
        self.assertEqual(r['cut_ticks'],[])
        self.assertEqual(r['significant_non_cut_ticks'],1)

    def test_real_avi_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()/'demo.avi'
            subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'examples'/'make_demo.py'),str(p)],check=True,timeout=30)
            r,data=adaptive_sheet(p,segment_seconds=12)
            self.assertEqual(r['selected_times_s'],[0,1.75,2,3.75,4,5.75])
            self.assertEqual(r['selection']['paired_cut_ticks'],[8,16])
            self.assertEqual(r['sampled_frames'],24)
            self.assertLess(r['sheet_pixels'],.25*r['full_sheet_pixels_same_samples'])
            with Image.open(io.BytesIO(data)) as im:
                self.assertEqual(list(im.size),r['sheet_size_px'])
                self.assertEqual(im.getpixel((112,87)),(0,0,0))
                self.assertEqual(im.getpixel((112,237)),(255,255,255))
            with self.assertRaises(ValueError):
                adaptive_sheet(p,expected_revision='stale')
            with self.assertRaises(ValueError):
                adaptive_sheet(p,segment_index=1)

    def test_partial_samples_are_explicit(self):
        frames=np.zeros((2,12,16,3),dtype=np.uint8)
        with patch('sea.adaptive_frames.source',return_value=('rev',{'duration_s':4.})), \
             patch('sea.adaptive_frames.source_revision',return_value='rev'), \
             patch('sea.adaptive_frames.sample_frames',return_value=frames):
            r,_=adaptive_sheet(Path('demo.avi'))
        self.assertEqual(r['visual_status'],'partial')
        self.assertEqual(r['expected_samples'],16)
        self.assertEqual(r['tail_after_last_sample_s'],3.75)
