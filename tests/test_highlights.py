import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
from sea.highlights import rank, sentence_rows, transcript


def rows():
    return [{'i':i,'end_s':(i+1)*12,'v':'sampled','a':'measured',
             'boundary':'start_of_video' if i==0 else 'observed',
             'samples':48,'expected':48,'cuts':[8,16] if i==1 else [],
             'peak':[20,.8 if i==1 else .02],
             'observed_ms':[[0,12000]],'low_ms':[] if i==1 else [[0,12000]]}
            for i in range(4)]


class HighlightTests(unittest.TestCase):
    def test_activity_is_provisional_and_visual(self):
        r=rank(rows(),12,4,48,min_seconds=8,max_seconds=20)
        self.assertTrue(r['whole_video_scanned'])
        best=r['candidates'][0]
        self.assertEqual(best['boundary_status'],'speech_unverified')
        self.assertGreater(best['visual_cut_count'],0)
        self.assertEqual(best['peak_changed_fraction'],.8)
        self.assertTrue(all(8<=v['duration_s']<=20 for v in r['candidates']))

    def test_complete_sentence_boundaries_only(self):
        spans=[{'start_s':a,'end_s':b,'complete_start':cs,'complete_end':ce,'text':t}
               for a,b,cs,ce,t in [(0,5,False,True,'fragment.'),(5,12,True,True,'Setup.'),
                                   (12,19,True,True,'Surprise!'),(19,24,True,True,'Payoff.'),
                                   (24,30,True,False,'trailing fragment')]]
        r=rank(rows(),12,4,48,spans,8,20)
        self.assertTrue(r['candidates'])
        for c in r['candidates']:
            i,j=c['sentence_index_range']
            self.assertTrue(spans[i]['complete_start'] and spans[j-1]['complete_end'])
            self.assertEqual(c['start_s'],spans[i]['start_s'])
            self.assertEqual(c['end_s'],spans[j-1]['end_s'])
            self.assertEqual(c['boundary_status'],'transcript_candidate')
        self.assertEqual(rank(rows(),12,4,48,[spans[0]],2,20)['candidates'],[])
        with self.assertRaises(ValueError):
            rank(rows(),12,4,48,[spans[1],spans[0]],2,20)

    def test_transcript_fragments(self):
        r=sentence_rows([(10.,10.5,' fragment.'),(11.,11.5,' Hello'),
                         (11.5,12.,' world!'),(13.,13.5,' trailing')],10,15)
        self.assertFalse(r[0]['complete_start'])
        self.assertTrue(r[1]['complete_start'] and r[1]['complete_end'])
        self.assertEqual(r[1]['text'],'Hello world!')
        self.assertFalse(r[2]['complete_end'])
        with self.assertRaises(ValueError):
            sentence_rows([(12.,11.,'wrong')],10,15)

    def test_optional_provider_and_no_audio(self):
        with patch('sea.highlights.source',return_value=('r',{'duration_s':48,'audio':True})), \
             patch('sea.highlights.source_revision',return_value='r'), \
             patch('sea.highlights.audio_samples',return_value=np.zeros(16000*4)), \
             patch('sea.highlights.transcribe_words',return_value=([(0.,1.,' Hello!')],'en')):
            r=transcript(Path('demo.mp4'),'r',0,4)
            self.assertEqual(r['status'],'transcribed_candidates')
            self.assertEqual(r['sentences'][0]['end_s'],1.)
        with patch('sea.highlights.source',return_value=('r',{'duration_s':48,'audio':True})), \
             patch('sea.highlights.audio_samples',return_value=np.zeros(16000)), \
             patch('sea.highlights.transcribe_words',side_effect=ImportError):
            self.assertEqual(transcript(Path('demo.mp4'),'r',0,4)['status'],'unavailable_or_failed')
        with patch('sea.highlights.source',return_value=('r',{'duration_s':48,'audio':False})):
            self.assertEqual(transcript(Path('demo.mp4'),'r',0,4)['status'],'no_audio_stream')

    def test_partial_coverage_and_no_audio(self):
        r=rank(rows()[1:],12,4,48,min_seconds=4,max_seconds=12)
        self.assertFalse(r['whole_video_scanned'])
        self.assertTrue(all(c['start_s']>=12 for c in r['candidates']))
        for row in (data:=rows()):
            row.update(a='not_present')
            row.pop('observed_ms')
            row.pop('low_ms')
        self.assertEqual(rank(data,12,4,48,min_seconds=4,max_seconds=12)['candidates'][0]['boundary_status'],'no_audio_stream')
