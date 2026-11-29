import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from sea.video_session import Sessions, TTL_S, audio_gaps
from sea.compact_video import encode


class VideoSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root=Path(tmp.name).resolve()
        cls.p=cls.root/'demo.avi'
        subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'examples'/'make_demo.py'),str(cls.p)],check=True,timeout=30)

    def setUp(self):
        self.env=patch.dict(os.environ,{'SEA_MEDIA_ROOTS':str(self.root)})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.now=[0.]
        self.sessions=Sessions(clock=lambda:self.now[0])

    def test_real_session_and_no_redecode(self):
        r=self.sessions.run('open',path=str(self.p),segment_seconds=4)
        sid=r['session_id']
        self.assertEqual(r['scanned_segment_range'],[0,0])
        r=self.sessions.run('scan',sid,max_segments=1)
        self.assertEqual(r['next_scan_cursor'],1)
        self.assertFalse(r['all_segment_rows_scanned'])
        self.assertNotIn('rows',r)
        r=self.sessions.run('scan',sid)
        self.assertTrue(r['all_segment_rows_scanned'])
        self.assertEqual(r['candidate_cuts'],2)
        with patch('sea.video_session.overview',side_effect=AssertionError('must not decode')):
            first=self.sessions.run('query',sid,query='cuts',limit=1)
            self.assertEqual(first['rows'][0]['cut_times_s'],[2.])
            self.assertEqual(first['next_cursor'],1)
            second=self.sessions.run('query',sid,query='cuts',cursor=first['next_cursor'])
            self.assertEqual(second['rows'][0]['cut_times_s'],[4.])
            self.assertIsNone(second['next_cursor'])
            audio=self.sessions.run('query',sid,query='audio')
            self.assertEqual(audio['rows'][0]['low_ms'],[[0,2000]])
            self.assertLessEqual(len(encode(audio)),4000)
            self.assertEqual(self.sessions.run('scan',sid)['candidate_cuts'],2)
        self.assertTrue(self.sessions.run('close',sid)['closed'])
        with self.assertRaises(ValueError):
            self.sessions.run('status',sid)

    def test_limits_expiry_and_authorization(self):
        ids=[self.sessions.run('open',path=str(self.p))['session_id'] for _ in range(4)]
        with self.assertRaises(ValueError):
            self.sessions.run('open',path=str(self.p))
        with patch.dict(os.environ,{'SEA_MEDIA_ROOTS':''}):
            with self.assertRaises(ValueError):
                self.sessions.run('status',ids[0])
        self.now[0]=TTL_S
        with self.assertRaises(ValueError):
            self.sessions.run('status',ids[0])
        self.assertTrue(self.sessions.run('open',path=str(self.p))['session_id'])

    def test_source_change_and_partial_range(self):
        r=self.sessions.run('open',path=str(self.p),segment_seconds=4,cursor=1)
        sid=r['session_id']
        r=self.sessions.run('scan',sid)
        self.assertEqual(r['scanned_segment_range'],[1,2])
        self.assertFalse(r['all_segment_rows_scanned'])
        self.assertIsNone(r['next_scan_cursor'])
        st=self.p.stat()
        os.utime(self.p,ns=(st.st_atime_ns,st.st_mtime_ns+2000000000))
        try:
            with self.assertRaisesRegex(ValueError,'changed'):
                self.sessions.run('query',sid)
        finally:
            os.utime(self.p,ns=(st.st_atime_ns,st.st_mtime_ns))

    def test_audio_unknown_not_silence(self):
        row={'i':0,'end_s':4,'a':'partial','observed_ms':[[0,500],[1000,2000]]}
        self.assertEqual(audio_gaps(row,4),[[500,1000],[2000,4000]])
        self.assertEqual(audio_gaps({**row,'a':'not_present'},4),[])

    def test_bounded_session_continuation(self):
        with patch('sea.video_session.MAX_ROWS',1):
            r=self.sessions.run('open',path=str(self.p),segment_seconds=4)
            r=self.sessions.run('scan',r['session_id'])
            self.assertEqual(r['scanned_segment_range'],[0,1])
            self.assertIsNone(r['next_scan_cursor'])
            self.assertEqual(r['resume_cursor'],1)
            self.assertFalse(r['all_segment_rows_scanned'])
