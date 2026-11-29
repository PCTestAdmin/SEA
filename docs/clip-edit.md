# Clip review and export

SEA does not choose a viral moment on its own. Use video_highlights and the host's editorial reasoning to choose the candidate.

## Preview

Call MCP clip_edit with path, start_s, end_s and action=preview. Optionally pass ordered timestamped sentences from video_highlights or host-verified speech evidence. The requested edges must match complete_start and complete_end flags; adjacent supplied spans limit padding. Unpunctuated/fragmentary boundaries are rejected. SEA measures up to 250 ms of audio on each side in 20 ms bins. Low RMS and peak only indicate low digital level, not absence of speech. Incomplete decoding or audio failures do not invent padding.

The result gives proposed start/end, duration, boundary status, source_revision and one small visual sheet of opening samples. Review actual audio and visual context before deciding final cut times. The opening sheet is not an attention or face/gesture detector. No speech is inferred from loudness.

## Export

Configure an existing dedicated absolute SEA_EXPORT_DIR in the MCP server environment. The input must still be inside SEA_MEDIA_ROOTS. Explicitly ask the user before exporting; after actual audio review, use clip_edit action=export, path, reviewed start_s/end_s, expected_revision from preview, filename (simple new name ending in .mp4), confirm=true and speech_reviewed=true for audio-containing videos. The latter records host review, not independently verified sentence completeness.

Layout source preserves aspect with maximum dimension 1280; vertical_fit pads to 720x1280 without cropping content. H.264/AAC re-encoding with FFmpeg libx264/AAC support; no keyframe-only copy. Up to 90 seconds and 100 MiB, 180-second encoder timeout. Temporary output is removed; existing files are never overwritten. Stream presence and container duration (within 0.5 s) are checked. Actual source-frame alignment is still quantized by source and encoder timestamps; do not claim frame-exact edits or perfect A/V sync. For subject-guided tracking see [reframe](reframe.md). No upload or publication. For separate SRT captions see [caption guide](captions.md).
