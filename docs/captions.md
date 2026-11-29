# Clip-relative SRT captions

Use the same final start/end times as the selected clip. First obtain timestamped sentence spans from video_highlights action transcribe (optional local Faster-Whisper) or verified external speech evidence. Review the words and times against the actual audio; ASR punctuation and times may be wrong.

Call clip_edit with action=captions, path, start_s, end_s and sentences (ordered source-relative start_s, end_s, complete_start, complete_end, text). Omit filename for a read-only SRT preview. Only complete spans wholly contained in the clip are used; a span crossing a clip edge or marked incomplete within the clip is rejected. Spans outside the clip are ignored. SEA offsets supplied times to clip-relative milliseconds and wraps text at 42 characters. Cues exceeding two lines, 42-character lines or 20 characters/sec are flagged for review; no fabricated timings are used to split long sentences. The tool does not prove all speech is covered.

After user approval, repeat with matching expected_revision, a simple new filename ending in .srt, confirm=true and speech_reviewed=true. SEA writes the UTF-8 sidecar exclusively in configured SEA_EXPORT_DIR, never overwriting a file. No raw subtitle markup or arbitrary output path. Maximum 80 cues, 24 KiB UTF-8, 90-second clip. No burn-in or word-by-word animation yet. Use an editor or player to import the SRT beside the MP4.

No extra model is needed for caption formatting; transcription is optional and separate.
