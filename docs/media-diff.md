# SEA Diff

Compare two authorized recordings from a manually aligned starting point. Useful for app regression review, recording comparison and locating visual/audio changes. No model is required.

## Scan

Call media_diff with path_a, path_b, cursor=0, start_a=0, start_b=0, sample_fps=2, visual_threshold=0.005, audio_threshold=0.015. Offsets are source-relative seconds; align equivalent events manually before comparing. Each page covers up to 12 seconds of common remaining duration. Follow next_cursor, passing source_revision_a as expected_a and source_revision_b as expected_b and keeping the same offsets and settings. Unpaired trailing time and initial skipped offsets remain outside comparison.

Video samples use the existing 448×252 letterboxed RGB decoder at 1/2/4 fps. A pixel changes when any channel differs by at least 24 on the 8-bit scale. A changed sample meets the changed-pixel fraction threshold. Changed_tick_ranges and unknown_tick_ranges are half-open page-local sample-index intervals; convert a tick to time by adding tick/fps to the corresponding source_range start. Peak reports the strongest observed change and normalized bounding box (letterboxed coordinates).

Audio is mono 16 kHz. Half-second bins compare absolute RMS amplitude difference against audio_threshold. The final bin may be shorter. Only fully paired bins are compared; short decoding is marked unknown. Peak includes each RMS level and waveform RMS difference at the maximum level-difference bin. Equal RMS does not imply equal audio; waveform differences are phase/time sensitive and are not the ranking criterion. Stream mismatch is separate from unavailable decoding or absent audio.

## Inspect

Repeat a page with sample_index set to an observed changed tick. SEA returns JSON plus one image containing A, B and red-tinted changed pixels. Times are approximate sampled positions, not exact source PTS. No image is transmitted during a normal scan. Use view_frame/listen_video_segment for source detail when supported.

## Interpretation

No automatic time alignment, registration, semantic comparison, action reconstruction, or code-level diagnosis. Compression, aspect ratio, camera motion and timing differences can create false positives. Quiet but different speech can have identical RMS. Unobserved frames, unmatched tails and missing streams cannot be called equal. Compare expected behavior, review actual evidence and reproduce the issue before claiming a regression.

Read-only, no persistent writes, no extra dependencies. Each page is bounded to 48 sampled images per source and 12 seconds of audio per source. Both source revisions are checked before and after decoding. CI includes known same-file identity and offset tests, small synthetic visual differences, partial audio coverage and MCP integration; real regression accuracy needs further evaluation.
