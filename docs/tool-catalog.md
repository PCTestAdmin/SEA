# MCP tool catalog

[Back to SEA](../README.md) · [Agent workflows](agent-workflows.md)

The full profile registers all tools. Set `SEA_MCP_PROFILE=video` for the 16-tool video profile. Some full-profile tools need local optional providers or explicit storage configuration.

| Tool | What your agent receives |
| :--- | :--- |
| `media_diff` | Aligned audiovisual comparison, compact changed ranges and on-demand difference images |
| `media_search` | Paginated literal speech phrase and sampled screen-text search with timestamps |
| `screen_debug` | Paginated screen-state changes and targeted diagnostic/literal OCR at selected timestamps |
| `inspect_media` | Duration, stream metadata and codecs |
| `sense_media` | Audio levels, dominant frequency, quiet intervals and video differences on a half-second timeline |
| `view_frame` | A PNG near a requested video timestamp |
| `sense_audio` | Spectral peaks, band power, 100 ms levels and threshold events |
| `audio_spectrogram` | Time-frequency PNG for visual investigation |
| `compare_recordings` | Numeric differences between equally long audio segments |
| `sense_video` | Sampled visual activity, histogram shifts, change regions and static intervals |
| `investigate_media` | Evidence-indexed multimodal report, temporal matches and frame follow-ups |
| `inspect_spatial` | Image-space grid, regional color and contrast measurements |
| `inspect_region` | PNG crop of a selected normalized image region |
| `sense_signals` | Numeric sensor CSV statistics, change events and correlations |
| `investigate_recording` | Bounded multi-window survey, ranked candidates, targeted refinement and coverage gaps |
| `remember_audio` | Explicitly save numeric audio baseline |
| `remember_signals` | Explicitly save numeric sensor baseline |
| `list_perception_memory` | List saved baseline IDs and labels |
| `recall_perception` | Retrieve historical evidence |
| `compare_perception` | Compare compatible saved summaries |
| `forget_perception` | Explicitly delete one saved record |
| `read_image_text` | OCR words, confidence and normalized boxes |
| `compare_images` | Measured screenshot differences and changed regions |
| `view_image_difference` | PNG overlay highlighting changed pixels |
| `find_image_template` | Single-scale grayscale template localization |
| `guided_workflows` | Read-only agent workflow discovery |
| `vision_status` | Optional detector readiness and checkpoint provenance |
| `detect_objects` | COCO object predictions, scores and bounding boxes |
| `view_detections` | Annotated image of model predictions |
| `open_vision_status` | Local OWLv2 provider readiness |
| `find_objects_by_text` | Text-conditioned object localization |
| `view_text_matches` | Annotated text-search results |
| `track_objects` | Tentative sampled object tracks and normalized movement |
| `view_object_tracks` | Annotated sampled-frame contact sheet |
| `capture_evidence` | Run and explicitly save a supported measurement report |
| `list_evidence` | List stored reports |
| `recall_evidence` | Retrieve and export a digest-checked JSON envelope |
| `verify_evidence` | Compare source bytes and stored report digest |
| `delete_evidence` | Explicitly delete one report |
| `measure_micro_motion` | Small image displacement and dominant vibration frequency estimates |
| `view_motion_waveform` | Plot measured displacement with invalid-sample gaps |
| `autorift_status` | Optional pinned autoRIFT provider discovery |
| `measure_displacement` | Native autoRIFT grid vectors with missing/interpolated masks |
| `view_displacement_field` | Visualize raw displacement field |
| `video_understanding_status` | Discover optional video and speech providers |
| `plan_video_analysis` | Contiguous whole-file segment plan, paginated |
| `analyze_video_page` | Local clip descriptions and timed speech transcripts |
| `view_adaptive_frames` | Small representative frame sheet with cut pairs and explicit sampling limitations |
| `view_video_segment` | Timestamped ordered frame sheet for host vision |
| `clip_edit` | Boundary preview, subject-guided reframe, SRT subtitles and authorized MP4 export |
| `video_highlights` | Ranked clip candidates with optional timestamped sentence constraints |
| `video_session` | Open, scan, query and close a bounded video investigation without raw evidence round trips |
| `compact_video_overview` | Direct compact video scan with a strict JSON byte budget and cursor |
| `summarize_video_scenes` | Candidate scenes, evidence-linked sample times and independent audio coverage |
| `scan_video_timeline` | Model-free contiguous visual/audio measurements and scene candidates |
| `read_video_frames` | Consecutive decoded frame ordinals and contact sheet |
| `view_video_frame_region` | Crop an exact decoded frame ordinal |
| `compare_video_frames` | Compare exact frame ordinals and show changes |
| `listen_video_segment` | Bounded WAV audio content for compatible hosts |
| `build_video_index` | Explicitly create/reuse local frame timestamp index |
| `read_video_index` | Paginated indexed frame metadata |
| `locate_video_frame` | Look up nearest timestamp or exact indexed ordinal |
| `remember_video_observation` | Save host-authored frame-range note with approval |
| `search_video_observations` | Search saved notes by literal text |
| `delete_video_index` | Delete index, visual descriptors and notes with approval |
| `build_visual_index` | Build reusable sampled visual fingerprints with approval |
| `search_visual_index` | Find similar whole-frame appearances by example |
| `search_video_template` | Page through video for a same-scale image patch |
| `delete_visual_index` | Delete visual fingerprints, retaining temporal metadata |
| `analyze_target` | Shared model-free target analysis and portable evidence |
| `inspect_analysis_view` | Validate inline evidence and project summary or page |

| `audit_video_coverage` | Validate sampled coverage and find missing segments |
| `relate_video_events` | Relate sampled visual and audio changes |

Use the native MCP tool schemas for exact arguments. See the individual guides for requirements and limitations.
