# Subject-guided vertical reframing

1. Select the exact final clip range using clip_edit preview and actual speech review.
2. Call clip_edit action=reframe with that path, start_s/end_s and expected_revision, without subject_box. The first sampled source image helps the host choose a textured patch covering the important subject.
3. Call reframe again with subject_box=[left,top,right,bottom] in normalized source-image coordinates (0–1). SEA samples at 2 fps, searches a bounded neighborhood using a fixed RGB template, and returns a three-image review sheet: green crop, amber matched patch. It reports sample counts, failure reason and plan_id without transmitting the trajectory.
4. If status=tracked_samples, inspect the crop and additional source images as needed. Matching a patch does not guarantee the full person, a second speaker, captions or other essential context is visible. If unsure or tracking fails, choose vertical_fit or a different subject.
5. Only after explicit user approval, call clip_edit action=export with layout=vertical_track, same final times, expected_revision, subject_box and reframe_plan_id from preview, filename, confirm=true and speech_reviewed=true where audio exists. SEA recomputes and checks the plan before re-encoding. No caller-supplied FFmpeg filter text is accepted.

Limitations: up to 90 seconds/180 samples, unrotated square-pixel sources only. Fixed-template matching can fail under occlusion, scene cuts, scale changes, lighting changes or repetitive textures. It is not identity, active-speaker or semantic tracking. The crop follows interpolated sampled positions; no evidence of intervening frames is implied. Existing output protections and export limits still apply.
