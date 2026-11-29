# Adaptive visual review

The MCP tool view_adaptive_frames accepts an authorized local video path, segment_index, segment_seconds (4/8/12), sample_fps (1/2/4), max_frames (2–8, default 6) and optional expected_revision. It returns one image and JSON metadata. Use the same settings and revision as a compact overview or session query.

SEA samples the whole requested segment locally (up to 48 frames). It retains the first and last available sample, prefers pairs immediately before and after sampled scene-change candidates, then significant non-cut pixel changes. Equal-strength candidates are distributed by distance to selected frames. Quiet sampled segments may return fewer than the budget. A single decoded sample returns one frame.

Each image tile is 224×150 pixels including a timestamp label. Two columns maximum. Metadata includes selected times and reasons, all within-segment candidate cut ticks, paired/unpaired cuts, significant non-cut count, selected non-cut count, actual/expected samples, maximum gap between selected samples, tail after the last sample, and output pixels compared with the existing full contact sheet at the same sampling rate.

This reduces transmitted visual material, not necessarily local decoding or model-specific token cost. Sampling can miss events between frames; a candidate cut is not semantic scene recognition. The tool does not inspect the preceding segment boundary. Unselected frames are not visually inspected by the host. Use view_video_segment, view_frame, read_video_frames or view_video_frame_region for detailed or exhaustive review. No model, persistence or extra dependency.

CI tests the controlled six-second AVI and frozen MP4: two cut pairs, six selected samples from 24 and less than 25% of the full sheet's pixel count. Real-world accuracy and actual model-token savings require independent measurement.
