# Video investigation sessions

The inspiration is REA's local tool-driven investigation model, applied to media. SEA is a measurement tool, not a model. It keeps compact evidence in a running MCP process and exposes filtered results on demand.

## MCP workflow

1. Call video_session with action=open, path=an authorized absolute local video path, segment_seconds=12 and sample_fps=4. Save the session_id.
2. Call action=scan with session_id and max_segments=6 until next_scan_cursor is null. Each result reports the scanned segment/time range, candidate cuts, incomplete segments and audio-gap count, not raw measurement rows.
3. Call action=query with session_id and query=cuts, review, audio, gaps or all. Optional limit=1–20 and output_budget_bytes=2048–16000; follow next_cursor. The cursor is the absolute segment index, not an event offset. Queries never decode media again. Audio ranges are relative milliseconds; unknown is not silence.
4. Use view_adaptive_frames for a compact visual review, then inspect actual source images, audio or detailed evidence using existing tools. For analyze_target use row i as cursor, the session's segment_seconds, fps and source_revision as expected_revision. Cut/review times are approximate sample times, not native frame ordinals.
5. Call action=close with session_id.

## Boundaries

Four sessions per process; 512 segment rows and 512 KiB serialized row data per session. Idle expiry after 900 seconds, checked on subsequent calls. Close frees the session's references; the independent short-lived compact scan cache may still contain measurements. No disk storage. If resume_cursor is non-null, close the session and open a new one with cursor=resume_cursor and the same settings. Retain the earlier coverage report if needed. A nonzero starting cursor cannot prove whole-video coverage. Restarting MCP discards sessions. Every read and scan checks media authorization and source revision. Stat-based revision is not a content hash.

The compact overview remains available in both MCP profiles and CLI. The session workflow itself requires a running MCP process; separate CLI invocations do not share session state.

No result asserts semantic completeness, causality or absence of events between samples. Inspect relevant source evidence and disclose unknown/unscanned/uninspected intervals.
