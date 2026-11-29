import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from sea.media_search import search,phrase_matches


class MediaSearchTests(unittest.TestCase):
    def test_phrase_unicode_and_boundary_ownership(self):
        words=[(28.,28.5,' Wir'),(29.8,30.1,' GRÜẞEN,'),(30.1,30.6,' euch!')]
        first=phrase_matches(words,'grüßen euch',0,30,0,35)
        self.assertEqual(len(first),1)
        self.assertEqual((first[0]['start_s'],first[0]['end_s']),(29.8,30.6))
        self.assertEqual(phrase_matches(words,'grüßen euch',30,60,25,65),[])
        self.assertEqual(phrase_matches([(0.,1.,' hello'),(5.,6.,' world')],'hello world',0,10,0,10),[])

    def test_speech_page_and_provider_failure(self):
        p=Path('demo.mp4')
        with patch('sea.media_search.source',return_value=('r',{'duration_s':65.,'audio':True})), \
             patch('sea.media_search.source_revision',return_value='r'), \
             patch('sea.media_search.audio_samples',side_effect=lambda p,a,b:np.zeros(round((b-a)*16000))), \
             patch('sea.media_search.transcribe_words',return_value=([(29.8,30.1,' Hello'),(30.1,30.6,' world!')],'en')):
            r=search(p,'hello world')
            self.assertEqual(r['decode_range_s'],[0,35])
            self.assertEqual(r['next_cursor'],1)
            self.assertEqual(r['matches'][0]['end_s'],30.6)
            r=search(p,'hello world',cursor=1)
            self.assertEqual(r['decode_range_s'],[25,65])
            self.assertEqual(r['matches'],[])
        with patch('sea.media_search.source',return_value=('r',{'duration_s':65.,'audio':True})), \
             patch('sea.media_search.source_revision',return_value='r'), \
             patch('sea.media_search.audio_samples',return_value=np.zeros(16000)), \
             patch('sea.media_search.transcribe_words',side_effect=ImportError):
            self.assertEqual(search(p,'hello')['status'],'unavailable_or_failed')

    def test_match_pagination(self):
        words=[(i*.1,i*.1+.05,' test') for i in range(30)]
        with patch('sea.media_search.source',return_value=('r',{'duration_s':4.,'audio':True})), \
             patch('sea.media_search.source_revision',return_value='r'), \
             patch('sea.media_search.audio_samples',return_value=np.zeros(64000)), \
             patch('sea.media_search.transcribe_words',return_value=(words,'en')):
            r=search(Path('demo.mp4'),'test')
            self.assertEqual(len(r['matches']),24)
            self.assertEqual(r['next_cursor'],0)
            self.assertEqual(r['next_match_offset'],24)
            r=search(Path('demo.mp4'),'test',match_offset=24)
            self.assertEqual(len(r['matches']),6)
            self.assertIsNone(r['next_cursor'])

    def test_screen_coverage_and_no_audio(self):
        def ocr(p,times,q,lang,rev):
            return {'frames':[{'time_s':t,'status':'measured','ocr_truncated':False,'lines_truncated':False,'lines':[]} for t in times]}
        with patch('sea.media_search.source',return_value=('r',{'duration_s':13.,'audio':False})), \
             patch('sea.media_search.source_revision',return_value='r'), \
             patch('sea.media_search.find_text',side_effect=ocr):
            r=search(Path('demo.mp4'),'error',mode='screen')
            self.assertEqual(r['sample_times_s'],[0,4,8])
            self.assertEqual(r['next_cursor'],3)
            r=search(Path('demo.mp4'),'error',mode='screen',cursor=3)
            self.assertEqual(r['sample_times_s'],[12])
            self.assertIsNone(r['next_cursor'])
            self.assertEqual(search(Path('demo.mp4'),'hello')['status'],'no_audio_stream')
