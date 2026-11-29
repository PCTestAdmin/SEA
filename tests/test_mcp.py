"""Real SDK client/stdio round trip. CI requires the SDK; offline core tests may skip."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import wave

@unittest.skipUnless(importlib.util.find_spec('mcp'), 'MCP SDK not installed')
class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_tools_and_result(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        with tempfile.TemporaryDirectory() as tmp:
            wav=Path(tmp)/'silence.wav'
            with wave.open(str(wav),'wb') as f:
                f.setparams((1,2,16000,0,'NONE','not compressed'))
                f.writeframes(b'\0' * 32000)
            memory_dir=Path(tmp)/'memory'
            memory_dir.mkdir()
            evidence_dir=Path(tmp)/'evidence'
            evidence_dir.mkdir()
            index_dir=Path(tmp)/'index'
            index_dir.mkdir()
            env=dict(os.environ,SEA_MCP_PROFILE='full',SEA_MEDIA_ROOTS=tmp,SEA_MEMORY_DIR=str(memory_dir),SEA_VISION_WEIGHTS='',SEA_OPEN_VISION_DIR='',SEA_SPEECH_MODEL_DIR='',SEA_EVIDENCE_DIR=str(evidence_dir),SEA_INDEX_DIR=str(index_dir))
            params=StdioServerParameters(command=sys.executable,args=['-m','sea.server'],env=env)
            async with stdio_client(params) as (reader,writer):
                async with ClientSession(reader,writer) as session:
                    await session.initialize()
                    tools=await session.list_tools()
                    self.assertEqual({t.name for t in tools.tools},{'inspect_media','sense_media','view_frame','sense_audio','audio_spectrogram','compare_recordings','sense_video','investigate_media','inspect_spatial','inspect_region','sense_signals','investigate_recording','remember_audio','remember_signals','list_perception_memory','recall_perception','compare_perception','forget_perception','read_image_text','compare_images','view_image_difference','find_image_template','guided_workflows','vision_status','detect_objects','view_detections','open_vision_status','find_objects_by_text','view_text_matches','track_objects','view_object_tracks','capture_evidence','list_evidence','recall_evidence','verify_evidence','delete_evidence','measure_micro_motion','view_motion_waveform','autorift_status','measure_displacement','view_displacement_field','video_understanding_status','plan_video_analysis','analyze_video_page','view_video_segment','scan_video_timeline','read_video_frames','view_video_frame_region','compare_video_frames','listen_video_segment','build_video_index','read_video_index','locate_video_frame','remember_video_observation','search_video_observations','delete_video_index','build_visual_index','search_visual_index','search_video_template','delete_visual_index','analyze_target','inspect_analysis_view','audit_video_coverage','relate_video_events','summarize_video_scenes','compact_video_overview','video_session','view_adaptive_frames','video_highlights','clip_edit','screen_debug','media_search','media_diff'})
                    prompts=await session.list_prompts()
                    self.assertIn('understand_video',{p.name for p in prompts.prompts})
                    prompt=await session.get_prompt('understand_video')
                    self.assertIn('next_cursor',prompt.messages[0].content.text)
                    result=await session.call_tool('analyze_target',{'path':str(wav),'duration_s':1})
                    self.assertFalse(result.isError)
                    evidence=result.structuredContent or json.loads(result.content[0].text)
                    result=await session.call_tool('inspect_analysis_view',{'evidence':evidence,'view':'page','limit':1})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['parent_evidence_id'],evidence['evidence_id'])
                    rejected=await session.call_tool('audit_video_coverage',{'evidence_pages':[evidence]})
                    self.assertTrue(rejected.isError)
                    result=await session.call_tool('sense_media',{'path':str(wav),'duration_s':1})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['observations']['low_level_bins'],2)

                    result=await session.call_tool('sense_audio',{'path':str(wav),'duration_s':1})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['events'],[])
                    image=await session.call_tool('audio_spectrogram',{'path':str(wav),'duration_s':1})
                    self.assertFalse(image.isError)
                    self.assertTrue(any(c.type=='image' and c.mimeType=='image/png' for c in image.content))
                    result=await session.call_tool('compare_recordings',{'path_a':str(wav),'path_b':str(wav),'duration_s':1})
                    self.assertFalse(result.isError)

                    result=await session.call_tool('investigate_media',{'path':str(wav),'duration_s':1})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['available_modalities'],{'audio':True,'video':False})
                    result=await session.call_tool('sense_video',{'path':str(wav),'duration_s':1})
                    self.assertTrue(result.isError)

                    from sea.acoustics import png
                    import numpy as np
                    still=Path(tmp)/'still.png'
                    still.write_bytes(png(np.zeros((32,32,3),dtype=np.uint8)))
                    result=await session.call_tool('inspect_spatial',{'path':str(still)})
                    self.assertFalse(result.isError)
                    result=await session.call_tool('inspect_region',{'path':str(still),'box':[0,0,.5,.5]})
                    self.assertFalse(result.isError)
                    self.assertTrue(any(c.type=='image' for c in result.content))

                    csv=Path(tmp)/'signals.csv'
                    csv.write_text('t,x,y\n0,1,2\n1,2,4\n',encoding='utf-8')
                    result=await session.call_tool('sense_signals',{'path':str(csv),'time_column':'t','channels':['x','y']})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['same_row_correlations'][0]['pearson_r'],1)

                    result=await session.call_tool('investigate_recording',{'path':str(wav),'span_s':1,'max_refinements':0})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['scan_windows'][0]['status'],'scanned')

                    result=await session.call_tool('remember_audio',{'path':str(wav),'label':'baseline','duration_s':1})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    record_id=data['id']
                    result=await session.call_tool('recall_perception',{'record_id':record_id})
                    self.assertFalse(result.isError)
                    result=await session.call_tool('forget_perception',{'record_id':record_id,'confirm':True})
                    self.assertFalse(result.isError)

                    result=await session.call_tool('compare_images',{'path_a':str(still),'path_b':str(still)})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['changed_pixel_fraction'],0)
                    result=await session.call_tool('guided_workflows',{})
                    self.assertFalse(result.isError)

                    result=await session.call_tool('vision_status',{})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertFalse(data['weights_configured'])
                    result=await session.call_tool('detect_objects',{'path':str(still)})
                    self.assertTrue(result.isError)

                    result=await session.call_tool('open_vision_status',{})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertFalse(data['directory_configured'])
                    result=await session.call_tool('find_objects_by_text',{'path':str(still),'queries':['cat']})
                    self.assertTrue(result.isError)

                    result=await session.call_tool('track_objects',{'path':str(wav),'duration_s':1})
                    self.assertTrue(result.isError)

                    result=await session.call_tool('capture_evidence',{'path':str(wav),'tool':'sense_audio','duration_s':1,'confirm':True})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    key=data['id']
                    result=await session.call_tool('verify_evidence',{'record_id':key,'path':str(wav)})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertTrue(data['source_matches'])
                    result=await session.call_tool('delete_evidence',{'record_id':key,'confirm':True})
                    self.assertFalse(result.isError)

                    import subprocess
                    demo=Path(tmp)/'motion.avi'
                    subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'examples'/'make_motion_demo.py'),str(demo)],check=True,timeout=30)
                    result=await session.call_tool('measure_micro_motion',{'path':str(demo),'box':[.1,.1,.9,.9]})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertAlmostEqual(data['frequency_x']['peak_hz'],3,places=2)
                    result=await session.call_tool('view_motion_waveform',{'path':str(demo),'box':[.1,.1,.9,.9]})
                    self.assertFalse(result.isError)
                    self.assertTrue(any(c.type=='image' for c in result.content))

                    result=await session.call_tool('autorift_status',{})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['supported_version'],'2.1.1')
                    result=await session.call_tool('measure_displacement',{'path_a':str(wav),'path_b':str(wav)})
                    self.assertTrue(result.isError)

                    result=await session.call_tool('plan_video_analysis',{'path':str(demo),'segment_seconds':4})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['total_segments'],1)
                    result=await session.call_tool('view_video_segment',{'path':str(demo),'segment_index':0,'segment_seconds':4})
                    self.assertFalse(result.isError)
                    self.assertTrue(any(c.type=='image' for c in result.content))
                    result=await session.call_tool('video_understanding_status',{})
                    self.assertFalse(result.isError)

                    result=await session.call_tool('scan_video_timeline',{'path':str(demo),'segment_seconds':4})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['results'][0]['visual_status'],'sampled')
                    result=await session.call_tool('read_video_frames',{'path':str(demo),'count':2})
                    self.assertFalse(result.isError)
                    self.assertEqual(json.loads(result.content[0].text)['frame_indices'],[0,1])
                    self.assertTrue(any(c.type=='image' for c in result.content))
                    result=await session.call_tool('view_video_frame_region',{'path':str(demo),'frame_index':0,'box':[0,0,.5,.5]})
                    self.assertFalse(result.isError)
                    result=await session.call_tool('compare_video_frames',{'path':str(demo),'frame_a':0,'frame_b':1})
                    self.assertFalse(result.isError)
                    audiovisual=Path(tmp)/'perception-av.avi'
                    subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'examples'/'make_demo.py'),str(audiovisual)],check=True,timeout=30)
                    result=await session.call_tool('listen_video_segment',{'path':str(audiovisual),'start_s':2,'duration_s':1})
                    self.assertFalse(result.isError)
                    self.assertTrue(any(c.type=='audio' and c.mimeType=='audio/wav' for c in result.content))

                    result=await session.call_tool('analyze_target',{'path':str(audiovisual),'segment_seconds':4,'page_size':2})
                    self.assertFalse(result.isError)
                    pages=[result.structuredContent or json.loads(result.content[0].text)]
                    result=await session.call_tool('relate_video_events',{'evidence_pages':pages})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertTrue(any(e['kind']=='scene_change_candidate' for e in data['events']))
                    result=await session.call_tool('summarize_video_scenes',{'evidence_pages':pages})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertGreaterEqual(data['scene_count'],2)
                    self.assertTrue(data['scenes'][0]['representative_samples'])
                    result=await session.call_tool('compact_video_overview',{'path':str(audiovisual),'segment_seconds':4})
                    self.assertFalse(result.isError)
                    self.assertEqual(len(result.content),1)
                    self.assertIsNone(result.structuredContent)
                    data=json.loads(result.content[0].text)
                    self.assertEqual([r['cuts'] for r in data['rows']],[[8],[0]])
                    self.assertLessEqual(len(result.content[0].text.encode('utf-8')),6000)
                    result=await session.call_tool('view_adaptive_frames',{'path':str(audiovisual)})
                    self.assertFalse(result.isError)
                    self.assertEqual(len(result.content),2)
                    data=json.loads(result.content[0].text)
                    self.assertEqual(data['selected_frames'],6)
                    self.assertEqual(data['selection']['paired_cut_ticks'],[8,16])
                    self.assertEqual(result.content[1].type,'image')
                    result=await session.call_tool('video_session',{'action':'open','path':str(audiovisual),'segment_seconds':4})
                    self.assertFalse(result.isError)
                    sid=json.loads(result.content[0].text)['session_id']
                    result=await session.call_tool('video_session',{'action':'scan','session_id':sid})
                    self.assertFalse(result.isError)
                    self.assertTrue(json.loads(result.content[0].text)['all_segment_rows_scanned'])
                    result=await session.call_tool('video_session',{'action':'query','session_id':sid,'query':'cuts'})
                    self.assertFalse(result.isError)
                    self.assertEqual([r['cut_times_s'] for r in json.loads(result.content[0].text)['rows']],[[2.],[4.]])
                    result=await session.call_tool('video_highlights',{'session_id':sid,'min_seconds':2,'max_seconds':5})
                    self.assertFalse(result.isError)
                    data=json.loads(result.content[0].text)
                    self.assertTrue(data['candidates'])
                    self.assertEqual(data['candidates'][0]['boundary_status'],'speech_unverified')
                    result=await session.call_tool('clip_edit',{'path':str(audiovisual),'start_s':2.,'end_s':4.})
                    self.assertFalse(result.isError)
                    self.assertEqual(len(result.content),2)
                    data=json.loads(result.content[0].text)
                    self.assertEqual(data['boundary_status'],'speech_unverified')
                    self.assertEqual(result.content[1].type,'image')
                    result=await session.call_tool('clip_edit',{'path':str(audiovisual),'start_s':2.,'end_s':4.,'action':'reframe'})
                    self.assertFalse(result.isError)
                    self.assertEqual(json.loads(result.content[0].text)['failure'],'choose_subject')
                    self.assertEqual(result.content[1].type,'image')
                    result=await session.call_tool('clip_edit',{'path':str(audiovisual),'start_s':2.,'end_s':4.,'action':'captions','sentences':[{'start_s':2.2,'end_s':3.8,'complete_start':True,'complete_end':True,'text':'Fixture caption.'}]})
                    self.assertFalse(result.isError)
                    data=json.loads(result.content[0].text)
                    self.assertEqual(data['status'],'preview')
                    self.assertIn('00:00:00,200 --> 00:00:01,800',data['srt'])
                    result=await session.call_tool('screen_debug',{'path':str(audiovisual)})
                    self.assertFalse(result.isError)
                    data=json.loads(result.content[0].text)
                    self.assertEqual([e['time_s'] for e in data['events']],[2.,4.])
                    self.assertIsNone(data['next_cursor'])
                    self.assertIsNone(result.structuredContent)
                    result=await session.call_tool('media_search',{'path':str(audiovisual),'query':'hello','mode':'speech'})
                    self.assertFalse(result.isError)
                    data=json.loads(result.content[0].text)
                    self.assertEqual(data['status'],'unavailable_or_failed')
                    self.assertEqual(data['matches'],[])
                    self.assertIsNone(data['next_cursor'])
                    result=await session.call_tool('media_diff',{'path_a':str(audiovisual),'path_b':str(audiovisual)})
                    self.assertFalse(result.isError)
                    data=json.loads(result.content[0].text)
                    self.assertEqual(data['visual']['changed_sample_count'],0)
                    self.assertEqual(data['audio']['changed_bin_count'],0)
                    self.assertIsNone(data['next_cursor'])
                    result=await session.call_tool('media_diff',{'path_a':str(audiovisual),'path_b':str(audiovisual),'start_b':2.,'sample_index':0})
                    self.assertFalse(result.isError)
                    self.assertEqual(json.loads(result.content[0].text)['review']['changed_fraction'],1.)
                    self.assertEqual(result.content[1].type,'image')
                    result=await session.call_tool('video_session',{'action':'close','session_id':sid})
                    self.assertFalse(result.isError)
                    result=await session.call_tool('build_video_index',{'path':str(audiovisual),'confirm':True})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['frame_count'],24)
                    revision=data['source_revision']
                    result=await session.call_tool('locate_video_frame',{'path':str(audiovisual),'relative_s':2})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['frame']['frame_index'],8)
                    result=await session.call_tool('remember_video_observation',{'path':str(audiovisual),'first_frame':8,'last_frame':15,'note':'white frame','confirm':True})
                    self.assertFalse(result.isError)
                    result=await session.call_tool('search_video_observations',{'path':str(audiovisual),'query':'white'})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(len(data['notes']),1)
                    result=await session.call_tool('build_visual_index',{'path':str(audiovisual),'frame_stride':2,'confirm':True})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['indexed_sample_count'],12)
                    result=await session.call_tool('search_visual_index',{'path':str(audiovisual),'reference_frame':0,'threshold':.99})
                    self.assertFalse(result.isError)
                    data=result.structuredContent or json.loads(result.content[0].text)
                    self.assertEqual(data['matching_sample_count'],7)
                    result=await session.call_tool('delete_visual_index',{'path':str(audiovisual),'confirm':True})
                    self.assertFalse(result.isError)
                    result=await session.call_tool('delete_video_index',{'source_revision':revision,'confirm':True})
                    self.assertFalse(result.isError)

    async def test_video_profile(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        async def inspect(profile):
            with tempfile.TemporaryDirectory() as tmp:
                env=dict(os.environ,SEA_MEDIA_ROOTS=tmp,SEA_MCP_PROFILE=profile)
                params=StdioServerParameters(command=sys.executable,args=['-m','sea.server'],env=env)
                async with stdio_client(params) as (reader,writer):
                    async with ClientSession(reader,writer) as session:
                        await session.initialize()
                        tools=(await session.list_tools()).tools
                        payload=json.dumps([t.model_dump(mode='json') for t in tools],separators=(',',':'))
                        if profile=='video':
                            self.assertEqual({t.name for t in tools},
                                {'inspect_media','compact_video_overview','view_frame','view_video_segment',
                                 'read_video_frames','view_video_frame_region','listen_video_segment',
                                 'sense_audio','analyze_target','video_session','view_adaptive_frames','video_highlights','clip_edit','screen_debug','media_search','media_diff'})
                            self.assertEqual({p.name for p in (await session.list_prompts()).prompts},{'understand_video'})
                            rejected=await session.call_tool('delete_video_index',{'source_revision':'unused'})
                            self.assertTrue(rejected.isError)
                        return len(payload.encode('utf-8'))
        full=await inspect('full')
        lean=await inspect('video')
        self.assertLess(lean,.30*full, f'video schema {lean} bytes / full {full} bytes')
        self.assertLess(lean,15000, 'Video schema must remain below 15 KB.')
