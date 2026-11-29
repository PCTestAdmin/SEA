import tempfile
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from sea.reframe import track,filter_for,make_plan
from sea.clip_edit import export
from sea.engine import run,probe
from sea.video_understanding import source_revision


def moving_frames():
    rng=np.random.default_rng(42)
    tile=rng.integers(0,256,(14,14,3),dtype=np.uint8)
    frames=np.zeros((8,90,160,3),dtype=np.uint8)
    for i in range(8):
        x=20+5*i
        frames[i,32:46,x:x+14]=tile
    return frames,[20/160,32/90,34/160,46/90]


class ReframeTests(unittest.TestCase):
    def test_moving_patch_and_loss(self):
        frames,box=moving_frames()
        rows,failure,_=track(frames,box)
        self.assertIsNone(failure)
        self.assertEqual([r['box_px'][0] for r in rows],list(range(20,60,5)))
        self.assertGreater(rows[-1]['pan'][0],rows[0]['pan'][0])
        frames[4:]=0
        rows,failure,_=track(frames,box)
        self.assertEqual(len(rows),4)
        self.assertEqual(failure,'template_lost')
        self.assertEqual(track(np.zeros_like(frames),box)[1],'low_texture')

    def test_ambiguity_and_crop_too_small(self):
        frames,box=moving_frames()
        frames[1,32:46,9:23]=frames[0,32:46,20:34]
        self.assertEqual(track(frames,box)[1],'ambiguous_match')
        self.assertEqual(track(frames,[0.,0.,.8,1.])[1],'subject_wider_than_crop')

    def test_real_tracked_mp4_export(self):
        # Uncompressed RGB input + lossless H.264 source; verify the new encoder path.
        frames,box=moving_frames()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            raw=root/'frames.rgb'
            raw.write_bytes(frames.tobytes())
            p=root/'moving.mp4'
            run('ffmpeg',['-hide_banner','-loglevel','error','-nostdin','-f','rawvideo',
                '-pixel_format','rgb24','-video_size','160x90','-framerate','2','-i',str(raw),
                '-c:v','libx264rgb','-crf','0','-threads','2',str(p)],1024)
            rev=source_revision(p)
            plan,report,data=make_plan(p,0.,4.,box,rev)
            self.assertEqual(report['status'],'tracked_samples',report)
            self.assertEqual(report['tracked_samples'],8)
            self.assertNotIn('trajectory',report)
            self.assertTrue(data.startswith(b'\x89PNG'))
            self.assertIn('crop=',filter_for(plan))
            with patch.dict(os.environ,{'SEA_EXPORT_DIR':str(root)}):
                with self.assertRaises(ValueError):
                    export(p,0.,4.,'bad.mp4',rev,True,False,'vertical_track',box,'invalid')
                r=export(p,0.,4.,'vertical.mp4',rev,True,False,'vertical_track',box,plan['plan_id'])
                video=next(s for s in probe(root/'vertical.mp4')['streams'] if s['codec_type']=='video')
                self.assertEqual((video['width'],video['height']),(720,1280))
                self.assertAlmostEqual(r['actual_duration_s'],4.,delta=.5)
                self.assertEqual(r['reframe_plan_id'],plan['plan_id'])
