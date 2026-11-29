<div align="center">

<img src="docs/assets/sea-hero.svg" alt="SEA — Sensory Extension for Agents. AI can think. SEA lets it perceive." width="100%">

# SEA — Sensory Extension for Agents

### Give your AI new senses.

**Give your AI measurable evidence from sound, video, images and recorded signals.**

[![GitHub stars](https://img.shields.io/github/stars/PCTestAdmin/SEA?style=flat-square&logo=github)](https://github.com/PCTestAdmin/SEA/stargazers)
[![Tests](https://github.com/PCTestAdmin/SEA/actions/workflows/test.yml/badge.svg)](https://github.com/PCTestAdmin/SEA/actions/workflows/test.yml)
[![MIT License](https://img.shields.io/badge/license-MIT-22b8cf?style=flat-square)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-64748b?style=flat-square)](https://modelcontextprotocol.io/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Version](https://img.shields.io/badge/version-0.31.0%20prototype-0891b2?style=flat-square)](pyproject.toml)

[Quick start](#quick-start) · [Showcase](#showcase) · [How it works](#how-it-works) · [Capabilities](#capabilities) · [Roadmap](#roadmap) · [FAQ](#faq)

</div>

---

Most AI assistants can reason about a description. But descriptions alone cannot tell them the frequency of a sound, when an image changed, or whether both events appeared in the same recording segment.

**SEA gives your agent access to the measurements themselves.** It is a local Model Context Protocol (MCP) extension, not another chatbot. Connect it to your existing assistant, select a recording, and ask a question.

> [!NOTE]
> SEA is an early open-source prototype. Audio, video, image-space and recorded sensor measurements plus optional pretrained object detection are implemented; live sensors, one-click desktop packages and semantic sound recognition are not yet available. Check the [live test results](https://github.com/PCTestAdmin/SEA/actions/workflows/test.yml) for platform verification.

## Quick start

**Requirements:** Python 3.10+, Git, FFmpeg and FFprobe available on PATH.

```bash
git clone https://github.com/PCTestAdmin/SEA.git
cd SEA
python -m pip install .
```

Create a dedicated media directory, close the client and run:

```bash
sea doctor
sea setup --client claude-desktop --media-root "/absolute/path/to/media"
```

Review the preview, then repeat with `--apply` to register SEA. Existing settings are preserved and the original config is backed up. Restart the client. Use `--client cursor` for Cursor, or `--config` for a compatible custom JSON configuration. Claude Desktop automatic path detection is limited to Windows and macOS.

Alternatively, install into a persistent isolated environment with `pipx install git+https://github.com/PCTestAdmin/SEA.git` (requires pipx and Git). SEA is not published on PyPI yet. See the [installation guide](docs/installation.md) for updates, troubleshooting and manual setup. No SEA account or API key is needed.

<details>
<summary><strong>Claude Desktop — configuration example</strong></summary>

Create a dedicated media folder and use the absolute path to the Python interpreter where SEA is installed. Merge this entry into your existing MCP configuration, replacing the example paths:

```json
{
  "mcpServers": {
    "sea": {
      "command": "/absolute/path/to/python",
      "args": ["-m", "sea.server"],
      "env": {
        "SEA_MEDIA_ROOTS": "/absolute/path/to/media"
      }
    }
  }
}
```

Restart the client. See the [Windows configuration and troubleshooting guide](docs/installation.md). Other clients with local MCP support can use the same command and environment.

</details>

**Try asking your agent:**

```text
Analyze my recording with SEA. Find unusual changes in
sound or image, tell me when they occur, and show me
the measurements behind your answer.
```

## Showcase

<div align="center">
<img src="docs/assets/sea-demo.svg" width="100%" alt="Measured demo timeline: a 440 Hz tone from approximately 2 to 4 seconds and visual changes at the same boundaries.">
</div>

### Can an AI locate a sound and a visual change in the same video?

Our reproducible six-second fixture contains a black scene, a white scene with a 440 Hz tone, and a return to black and quiet. SEA analyzes the audio and video on a shared approximate timeline.

| Evidence | Recorded result |
| :--- | :--- |
| Dominant frequency during tone | 440 Hz |
| Tone detected | Approximately 2–4 s |
| Visual change bins | 2 |
| Sampled video frames | 24 |
| Overall digital RMS level | −18.09 dBFS |

These are historical measurements from the original MP4 synthetic test, not a live AI screenshot or a real-world benchmark. The illustration shows the reported tone and the known fixture scenes. Temporal overlap does not establish causation.

**Reproduce it yourself** — generate the fixture and ask your agent to inspect it:

```bash
python examples/make_demo.py /absolute/path/to/media/demo.avi
```

[Demo generator](examples/make_demo.py) · [Original MP4 JSON evidence](examples/demo-report.json) · [Test assertions](tests/test_engine.py)

### Acoustic evidence

Ask your agent to locate level changes, inspect frequency peaks and compare two equally long recording segments. SEA returns 100 ms level measurements, a time-frequency image and numeric differences rather than a guessed sound label.

```text
Use SEA to analyze this recording. Locate abrupt level changes,
inspect the spectrogram, and compare it with my reference recording.
Distinguish measured differences from possible explanations.
```

[Acoustic analysis guide](docs/acoustics.md) · [Reproducible acoustic tests](tests/test_acoustics.py)

### Investigate, don't just inspect

`investigate_media` brings the audio and visual engines together. It assigns evidence IDs, matches nearby point events and recommends timestamps for deeper frame inspection. The agent can then interpret and cross-check those observations.

```mermaid
flowchart LR
    A["Sense"] --> B["Measure"]
    B --> C["Correlate"]
    C --> D["Inspect evidence"]
    D --> E["Agent explains"]
```

```text
Investigate my video with SEA. Find changes in sound and image,
check whether they occur close together, then inspect the most
relevant frames. Explain the evidence and what remains unknown.
```

[Investigation guide](docs/investigation.md) · [Reproducible tests](tests/test_vision.py)

### Autonomous coarse-to-fine investigation

SEA can survey a recording, rank measured changes, revisit up to two promising windows and expose what it did not inspect. It operates within a bounded local decoding budget.

```text
Survey my recording with SEA. Investigate the strongest audio
and visual changes, inspect relevant frames, and tell me which
parts were not analyzed. Separate observations from hypotheses.
```

[Autonomous survey guide](docs/survey.md) · [Survey tests](tests/test_survey.py)

### Perception memory

Save an audio or sensor baseline explicitly and compare future measurements even after restarting the agent. Memory is disabled by default. Only numeric summaries and user-selected labels are saved; no raw recordings or source paths.

```text
Save this recording as my reference baseline.
Compare today's recording with that baseline and report
the measured differences without guessing the cause.
```

[Enable and use perception memory](docs/memory.md)

### Screenshot intelligence and agent skill

Read visible text with optional local Tesseract, locate changed screenshot regions, visualize pixel differences, or locate a known same-scale icon using template matching. These are not semantic object labels.

Install the official free Agent Skill separately:

```bash
npx skills add PCTestAdmin/SEA --skill sea-perception
```

Requires Node.js for the skill installer. The skill does not install the MCP server; follow Quick start first. [Skill source](skills/sea-perception/SKILL.md) · [Image guide](docs/images.md)

### Vision AI

Optional local pretrained object detection for common COCO classes in photos and individual video frames. Receive labeled bounding boxes, model scores, model provenance and a visual overlay. No model is downloaded automatically.

```text
Detect objects in my image with SEA, show the marked regions,
and explain which predictions need human verification.
```

[Enable Vision AI](docs/vision-ai.md) · [Detector tests](tests/test_detector.py)

### Open Vision

Find visual objects using short text descriptions instead of a fixed label catalog. Optional local OWLv2 returns ranked matches and normalized regions, with an annotated image for verification. English short descriptions work best. No automatic model downloads.

```text
Find a red cup, a computer mouse and a laptop in my photo.
Show the matching regions and explain uncertain predictions.
```

[Open Vision setup](docs/open-vision.md) · [Tests](tests/test_openvision.py)

### Object Tracking

Follow tentative COCO object tracks across sampled video frames. SEA links mutually unique, overlapping same-class detections, reports normalized movement, and breaks tracks when matching becomes ambiguous. Inspect an annotated contact sheet to verify the observations.

```text
Track the cat in my video using SEA. Show the sampled frames,
where the detected object moved, and where tracking was interrupted.
```

[Object Tracking guide](docs/tracking.md) · [Tests](tests/test_tracking.py)

### Verifiable evidence

Explicitly capture a supported measurement as a content-addressed JSON report with source SHA-256, analyzer parameters and engine version. Retrieve it in future sessions and check whether the source bytes still match.

[Evidence guide](docs/evidence.md)

### Micro-Motion Intelligence

Measure small image translations in a selected mechanical region, estimate dominant vibration frequency and inspect a displacement waveform. Optional reference-region subtraction compensates shared translation. No extra AI model needed.

```bash
python examples/make_motion_demo.py /absolute/path/to/media/motion.avi
```

Ask your agent to measure the region [0.1,0.1,0.9,0.9] at 24 fps for 4 seconds. The synthetic fixture has a known 3 Hz, 0.4 pixel oscillation. These are fixture inputs; see CI for validation. [Motion guide](docs/micro-motion.md)

### NASA JPL autoRIFT integration

Use the optional official autoRIFT 2.1.1 package to estimate local displacement between aligned image pairs. SEA reports raw upstream vectors and distinguishes matched, interpolated and missing points. It does not claim NASA endorsement or metric measurement. Native provider verification is a separate CI job.

[Installation and limitations](docs/displacement.md) · [Upstream NASA JPL project](https://github.com/nasa-jpl/autoRIFT)

### Universal Video Perception

**Your AI reasons. SEA provides the senses.** No extra AI model, API key or model weights are needed for the core video workflow. Navigate an entire MP4 in contiguous timed segments, inspect actual ordered frames, compare exact decoded frame ordinals, crop details, measure visual and audio changes, and return original audio excerpts as MCP WAV content.

```text
Use SEA to examine my entire MP4 from beginning to end.
Visit every timeline page and inspect ordered frame evidence.
Investigate important details, listen where supported, then explain
what happened and how events relate, citing the times and evidence.
```

[Universal Video Perception](docs/video-perception.md) · [Optional legacy model providers](docs/video-understanding.md)

### Temporal Index

With explicit permission, build a reusable local index of decoded frame ordinals, stream timestamps and keyframe flags. Locate frames by time without decoding the video again for metadata, and save searchable host-authored observations tied to frame ranges. No AI model, raw frame archive or embedding service required.

[Temporal Index guide](docs/temporal-index.md)

### Visual Search

Find recurring visual appearances in a video without an additional AI model. Build an opt-in index of classical color and luminance fingerprints, search by a reference image or indexed frame, then inspect the matching source frames. Search for a specific same-scale textured image patch using paginated template matching.

[Visual Search guide](docs/visual-search.md)

### One investigation interface

Start with `analyze_target` through MCP or `sea analyze` at the terminal. SEA selects the model-free workflow for the target and returns a portable evidence envelope, coverage and follow-up tools. Native MCP prompts and the same terminal guidance help agents investigate rather than guess.

```bash
# Set SEA_MEDIA_ROOTS to an existing authorized folder first.
sea analyze /absolute/path/to/media/demo.avi --json > evidence.json
sea inspect-evidence evidence.json --view summary
sea guided-workflows understand-full-video
```

[Agent workflows, CLI and evidence contracts](docs/agent-workflows.md)

### Video coverage audit

Agents can now audit portable video analysis pages with `audit_video_coverage` (MCP) or `sea audit-video-coverage` (CLI). SEA checks the source revision and sampling settings, rejects overlapping segments, reports missing time ranges and separates submitted rows from incomplete visual/audio measurements or unavailable boundaries.

```bash
sea analyze /absolute/path/to/media/demo.avi --segment-seconds 4 --page-size 1 > page0.json
sea analyze /absolute/path/to/media/demo.avi --segment-seconds 4 --page-size 1 --cursor 1 > page1.json
sea audit-video-coverage page0.json page1.json
```

[Coverage audit guide](docs/video-coverage.md). A complete audit of sampled measurements does not prove that every native frame was inspected or that the host understood every event. No new model or dependency required.

### Spatiotemporal event relations

SEA measures changed 4 × 4 image tiles and connects consecutive visual changes within two seconds, reporting overlap of their tile sets. It also links nearby audio low-level transitions within half a second. Each event references the source evidence envelope and segment. Gaps and incomplete segments interrupt the chain; scene candidates are not treated as object tracking.

```bash
sea relate-video-events page0.json page1.json --limit 50
```

Or call MCP `relate_video_events` with 1–16 v0.22 analysis envelopes; follow `next_offset`. No new model or dependencies. The host must inspect the actual media and reason about meaning.

[Event relations guide](docs/event-relations.md)

### New in v0.31 — Subject-guided vertical reframing

`clip_edit` action `reframe` previews a selected clip's first source image, then tracks a host-selected normalized subject patch using bounded local template matching. It proposes a 9:16 crop path and returns a compact review sheet. Low texture, ambiguous matches, loss, incomplete sampling or a subject too wide for the crop block tracked export. Use `vertical_fit` instead when necessary.

Export `vertical_track` only after reviewing the crop and supplying the same subject box and preview plan ID. SEA recomputes the plan, verifies its digest and interpolates crop coordinates during encoding. No new model dependency; this is not face identification, active-speaker detection or guaranteed tracking between samples. [Reframe guide](docs/reframe.md).

### New in v0.30 — Clip boundary review and MP4 export

`clip_edit` previews a selected short clip, optionally constraining its boundaries to supplied complete sentence spans and adding up to 250 ms of observed low-level audio padding on each side without crossing adjacent supplied sentences. A small opening contact sheet shows the first, maximum-change and last samples of the opening three seconds. The host still verifies spoken context and visual interest.

With an explicitly configured `SEA_EXPORT_DIR`, user approval, matching source revision and reviewed audio boundaries, export a new H.264/AAC MP4 without overwriting existing files. Choose source aspect ratio or a padded 720×1280 vertical layout. Re-encoding avoids keyframe-only stream copying; duration and stream presence are checked, but frame-exact source alignment and sentence completeness are not guaranteed. [Clip editing guide](docs/clip-edit.md).

### New in v0.29 — Short-form highlight finder

`video_highlights` ranks candidate clips from a scanned video session using local visual change and audio activity. Supply timestamped sentence spans with complete_start/complete_end flags to constrain cut proposals to candidate sentence boundaries. An optional local Faster-Whisper word-timestamp transcription action provides approximate sentence spans without a vision model. Inspect adaptive frames, verify spoken context, then let the host choose a strong hook and payoff. Without transcript evidence, speech boundaries remain unverified; activity scores are not viral probabilities. [Highlight workflow](docs/highlights.md).

### New in v0.28 — Adaptive visual review

`view_adaptive_frames` selects useful sampled frames locally and returns one small contact sheet instead of every sampled frame. It retains segment endpoints, prioritizes before/after cut pairs, then significant local pixel changes. Quiet sampled segments may return just two frames. The output reports selected timestamps, unpaired cut candidates, sample completeness and gaps between selected frames. Choose 2–8 frames per segment; no model or new dependency.

The real AVI and frozen MP4 smoke tests require all two cut pairs to be represented and the adaptive image to use less than 25% of the existing full contact sheet's pixels at the same sampling rate. Pixel count is not a measured vision-token count. The host must still inspect question-relevant full/native frames when needed. [Adaptive review guide](docs/adaptive-review.md).

### New in v0.27 — Video investigation sessions

For multi-step video questions, use `video_session` over MCP. Open a local authorized file once, scan successive batches, query stored scene-cut candidates, review times, audio or coverage gaps, and close. The agent passes only a session ID instead of repeating evidence JSON. Scan returns progress, not raw measurements. Query output has a 2–16 KB JSON budget.

Sessions are in-process, bounded to four open sessions, 512 compact segment rows and 512 KiB serialized row data per session, and expire after 15 minutes of inactivity. A continuation cursor enables longer files without claiming whole-video coverage. No new model, disk writes or raw media retention. [Investigation session guide](docs/video-sessions.md).

### New in v0.26 — Lean MCP profile and local scan reuse

For video-focused agents, configure the optional `SEA_MCP_PROFILE=video` environment setting or preview setup with:

```bash
sea setup --client claude-desktop --media-root "/absolute/path/to/media" --profile video
```

Apply after reviewing the preview; an existing different entry requires explicit `--replace`. Restart the client. The video profile registers only thirteen core tools and one video prompt; full remains the default for compatibility. It does not register persistent memory/index tools or standalone optional-model tools. Highlight transcription remains optional; clip export requires explicit configuration and approval. The SDK integration test targets less than 30% of the full tool-schema JSON size, not a measured token count.

Repeated compact video scans now reuse complete segment measurements in a bounded, process-local LRU (128 entries, 256 KiB serialized payloads, five-minute TTL). No files or raw media are cached. Source revision and sampling settings are checked; incomplete segments are not cached. Disable with `SEA_SCAN_CACHE=off`. The cache saves repeated decoding within a running MCP process, not across separate CLI invocations.

### New in v0.25 — Low-token video workflow

Start with `compact_video_overview` instead of sending full measurement pages to the host and back. SEA decodes and summarizes locally, then returns a single compact JSON text with a strict 2–16 KB output budget (default 6 KB). Follow `next_cursor` without resending previous results. Keep the default 4 fps for temporal detail or select 1–2 fps for a faster, coarser overview.

```bash
sea compact-video /absolute/path/video.mp4 --output-budget-bytes 6000
```

All sampled scene-cut candidates are retained, along with visual review timestamps, audio coverage/low-level ranges, and incomplete statuses. Retrieve full evidence or actual images only for the needed intervals. The CI regression test requires the complete compact demo response to be under 40% of the raw measurement rows' serialized JSON size. This is a byte-size target, not a measured model-token or cost saving. [Low-token workflow guide](docs/low-token-video.md).

### New in v0.24 — Evidence-based scene navigation

`summarize_video_scenes` turns 1–16 portable analysis pages into a compact, chronological scene-candidate timeline. It merges continuous sampled segments across verified boundaries, separates candidate cuts from unknown visual spans, keeps independent audio measurements even if visual decoding fails, and returns representative sample timestamps with evidence references. Audio summaries distinguish observed low-level audio, absent streams and unobserved time.

```bash
sea summarize-video-scenes page0.json page1.json --limit 20
```

Use the same tool name via MCP and follow `next_offset`. No additional model, dependency, media decode or persistent storage. These are navigation hints, not semantic scene descriptions or exhaustive frame coverage. [Scene navigation guide](docs/scene-navigation.md).

### New in v0.23 — SEA Reality Benchmark

Evaluate the same host model with and without SEA on identical MP4 inputs. Freeze video hashes and human-verified multiple-choice questions, keep answer keys separate, then score both runs locally. The report distinguishes gains, regressions, abstentions, real versus synthetic clips and runtime. The included controlled MP4 smoke fixture validates the evaluation pipeline; no real-world model improvement has been measured yet.

```bash
sea-benchmark --help
```

[Benchmark protocol and real-video dataset guidance](docs/reality-benchmark.md) · [Controlled smoke spec](benchmarks/smoke_spec.json)

## What could you use SEA for?

<table>
<tr>
<td width="50%" valign="top"><h3>Everyday recordings</h3><p>Find the time at which an unusual sound or visual change occurs in a recording. Inspect that segment instead of searching manually.</p></td>
<td width="50%" valign="top"><h3>Creators &amp; musicians</h3><p>Compare digital audio levels, find quiet sections and inspect the dominant frequency of a recorded tone.</p></td>
</tr>
<tr>
<td valign="top"><h3>Gamers &amp; streamers</h3><p>Locate large visual transitions or quiet audio intervals in a captured gameplay or stream clip.</p></td>
<td valign="top"><h3>Developers &amp; IT</h3><p>Investigate a screen recording of an issue, find relevant visual changes and request timestamp-selected frames.</p></td>
</tr>
</table>

These are suggested workflows using the current measurements, not claims that SEA recognizes every event or diagnoses its cause.

## How it works

```mermaid
flowchart LR
    A["Your AI assistant"] <-->|MCP stdio| B["SEA"]
    B --> C["Local media"]
    C --> D["Audio measurements"]
    C --> E["Video measurements"]
    D --> F["Shared timeline"]
    E --> F
    F --> B
```

SEA uses FFmpeg to decode selected local media and NumPy to calculate signal features. The agent receives structured results and can request a particular frame for closer inspection. It decides how to interpret the evidence; SEA reports measurements and their limitations.

## Capabilities

| Tool | What your agent receives |
| :--- | :--- |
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
| `clip_edit` | Boundary preview, opening visual evidence and explicitly authorized MP4 export |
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

<details>
<summary><strong>Supported media and measurement limits</strong></summary>

| Input / parameter | Current support |
| :--- | :--- |
| Audio | WAV, MP3, FLAC, M4A, OGG, OPUS |
| Video | MP4, MOV, MKV, WebM, AVI |
| Still images | PNG, JPEG (spatial tools only) |
| Sensor logs | Numeric UTF-8 CSV, up to 2 MiB / 20,000 rows |
| Maximum file size | 2 GiB |
| Analysis window | 0.25–120 s visual, 0.25–30 s acoustic/investigation, 0.25–60 s combined legacy tool |
| Audio sampling | First audio stream, mono, 16 kHz |
| Video sampling | First video stream, grayscale, 160 × 90, 4 fps |
| Timeline | Approximate half-second bins |
| Survey span | Up to 30 min, sampled (not exhaustive) |

Decoder support depends on the FFmpeg installation. Frame differences are not object tracking or proof of movement. Audio levels are not calibrated physical loudness or proof of clipping. A dominant frequency does not identify a sound source. Exact audiovisual sync, speech transcription and semantic music analysis are outside the current scope.

</details>

## Privacy by design

- Local processing of explicitly configured media folders.
- No SEA cloud account, remote media URL input, microphone capture or background service.
- Perception memory is disabled unless SEA_MEMORY_DIR is configured; save and delete operations require explicit user approval.
- No uploads initiated by SEA. Tool results, including requested frames, are returned to your MCP host and may be transmitted to its model provider.
- Folder restrictions are not an operating-system sandbox. Use trusted media in a dedicated directory and keep FFmpeg updated.

See [installation and usage details](docs/installation.md).

## Roadmap

- [x] Local audio and video analysis engine
- [x] Structured MCP tool implementation
- [x] Reproducible audiovisual example
- [x] Preview-first client registration, backups and prerequisite checks
- [ ] Verified client integration and cross-platform installation
- [x] Official Agent Skill and guided workflow discovery
- [x] Screenshot OCR, pixel differences and template localization
- [x] Optional local COCO object detector
- [x] Optional text-conditioned OWLv2 detection
- [x] Sampled COCO object tracking and visual contact sheets
- [x] Opt-in content-addressed evidence reports for selected analyzers
- [x] Experimental small-motion measurement and waveform
- [x] Optional autoRIFT adapter (native verification tracked in CI)
- [x] Model-free whole-file timeline, frame navigation, audio content and visual evidence
- [x] Optional legacy semantic provider interfaces (model verification pending)
- [ ] One-click desktop extension / package distribution
- [ ] More precise timestamp alignment and labeled benchmarks
- [x] Spectrograms, threshold-based audio event localization and recording comparisons
- [x] Evidence-indexed multimodal investigation and sampled visual change regions
- [x] Image-space spatial analysis and region inspection
- [x] Numeric sensor-log analysis and paired-channel correlations
- [x] Budgeted coarse-to-fine recording investigation
- [ ] Physical depth and live sensor integration
- [x] Opt-in persistent audio and sensor baseline history

The long-term goal is a modular perception layer for AI agents. We prioritize features that yield observable, testable information rather than adding tools for their own sake.

## FAQ

<details>
<summary><strong>Is SEA an AI model?</strong></summary>

No. SEA adds media analysis tools to an existing assistant. It does not replace the model.

</details>

<details>
<summary><strong>Can I use it with Claude, Cursor or Codex?</strong></summary>

SEA exposes a local MCP stdio server. SEA provides configuration helpers for Claude Desktop and Cursor; compatible clients can also be configured manually. The current prototype does not claim verified compatibility with every client or platform; see the [setup guide](docs/installation.md).

</details>

<details>
<summary><strong>Can SEA understand music or diagnose an unusual noise?</strong></summary>

Not by itself. It can measure frequencies, levels and timestamps; interpreting a complex sound requires further evidence. No automatic source identification or machine diagnosis is implemented.

</details>

<details>
<summary><strong>Can I analyze files without an AI assistant?</strong></summary>

Yes. The same engine has a diagnostic CLI. See [command-line usage](docs/installation.md#command-line-usage).

</details>

<details>
<summary><strong>Does SEA need internet access?</strong></summary>

The media engine needs no network connection. Installing dependencies may require internet access, and your chosen AI host may use a cloud model.

</details>

## Documentation

| Guide | Content |
| :--- | :--- |
| [Installation & troubleshooting](docs/installation.md) | Prerequisites, platform configuration, CLI |
| [Agent workflows & CLI](docs/agent-workflows.md) | Shared analysis, portable evidence and MCP prompts |
| [Visual Search](docs/visual-search.md) | Model-free appearance search and template localization |
| [Temporal Index](docs/temporal-index.md) | Persistent frame timestamps and searchable observations |
| [Universal Video Perception](docs/video-perception.md) | Model-free timeline, exact frame ordinals, audio and visual evidence |
| [Optional model providers](docs/video-understanding.md) | Legacy opt-in descriptions and speech |
| [Precision Displacement](docs/displacement.md) | Optional NASA JPL autoRIFT provider |
| [Micro-Motion](docs/micro-motion.md) | Mechanical motion measurement and reproducible fixture |
| [Evidence system](docs/evidence.md) | Content-addressed reports and source verification |
| [Object Tracking](docs/tracking.md) | Sampled tracks, ambiguity handling and image-space movement |
| [Open Vision](docs/open-vision.md) | Optional text-conditioned detection |
| [Vision AI](docs/vision-ai.md) | Optional pretrained object detection and setup |
| [Screenshot intelligence](docs/images.md) | OCR, visual comparison and templates |
| [Agent Skill](skills/sea-perception/SKILL.md) | Agent instructions and workflows |
| [Perception memory](docs/memory.md) | Opt-in SQLite baseline history and comparison |
| [Autonomous survey](docs/survey.md) | Sampling plan, ranking, refinement and coverage |
| [Sensor signals](docs/signals.md) | CSV schema, thresholds and paired-channel analysis |
| [Spatial analysis](docs/spatial.md) | Image grids, normalized regions and crops |
| [Multimodal investigation](docs/investigation.md) | Visual measurements, correlation and follow-up workflow |
| [Acoustic analysis](docs/acoustics.md) | Spectrograms, measurements, comparisons and limitations |
| [Example evidence](examples/demo-report.json) | Structured demo output |
| [Development tests](tests/) | Engine and MCP integration tests |
| [License](LICENSE) | MIT |

## Contributing

SEA is at the beginning of its journey. If you find an interesting use case, [share it in an issue](https://github.com/PCTestAdmin/SEA/issues). Include the kind of media, the question you asked and what the agent could or could not determine. Avoid posting private recordings.

Bug reports, reproducible benchmarks, new analysis modules and documentation contributions are welcome.

<div align="center">

**If SEA gives your agent a useful new capability, consider [starring the project](https://github.com/PCTestAdmin/SEA).**

MIT licensed · Built in the open

</div>
