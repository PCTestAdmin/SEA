import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from sea.screen_debug import transitions,scan,relevant_lines,find_text
from sea.compact_video import encode


class ScreenDebugTests(unittest.TestCase):
    def test_small_and_accumulated_changes(self):
        frames=np.zeros((4,100,100,3),dtype=np.uint8)
        frames[1:,:5,:5]=255
        frames[2:,:5,5:10]=255
        frames[3:,:5,10:15]=255
        events=transitions(frames,0,2,.005)
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['time_s'],1.)
        self.assertEqual(events[0]['kind'],'accumulated')
        self.assertEqual(events[0]['box'],[0.,0.,.1,.05])
        self.assertEqual(transitions(frames[:1],12,2,.005,frames[-1])[0]['tick'],0)

    def test_real_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()/'demo.avi'
            subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'examples'/'make_demo.py'),str(p)],check=True,timeout=30)
            r=scan(p)
            self.assertEqual([e['time_s'] for e in r['events']],[2.,4.])
            self.assertEqual(r['sampled_frames'],12)
            self.assertIsNone(r['next_cursor'])
            self.assertLess(len(encode(r)),3000)
            with self.assertRaises(ValueError):
                scan(p,expected_revision='stale')

    def test_targeted_ocr_and_failure(self):
        report={'words':[{'line_id':'1','text':'Error:','box':[0.,0.,.1,.1],'confidence':90},
                         {'line_id':'1','text':'timeout','box':[.1,0.,.2,.1],'confidence':80},
                         {'line_id':'2','text':'Welcome','box':[0.,.2,.2,.3],'confidence':95}],
                'truncated':False}
        lines,n=relevant_lines(report)
        self.assertEqual(n,1)
        self.assertEqual(lines[0]['text'],'Error: timeout')
        self.assertEqual(relevant_lines(report,'WELCOME')[0][0]['text'],'Welcome')
        with patch('sea.screen_debug.source',return_value=('r',{'duration_s':6})), \
             patch('sea.screen_debug.source_revision',return_value='r'), \
             patch('sea.screen_debug.ocr_frame',side_effect=[report,RuntimeError('missing')]):
            r=find_text(Path('demo.avi'),[1.,2.])
            self.assertEqual(r['frames'][0]['status'],'measured')
            self.assertEqual(r['frames'][1]['status'],'unavailable_or_failed')
            self.assertEqual(r['frames'][0]['lines'][0]['mean_ocr_confidence'],85.)
        with self.assertRaises(ValueError):
            find_text(Path('demo.avi'),[0,1,2,3])
