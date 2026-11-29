<div align="center">

<img src="docs/assets/sea-hero.svg" alt="SEA — Sensory Extension for Agents. Give your agent senses." width="100%">

# SEA · Sensory Extension for Agents

### Give your agent senses.

**One local MCP for video, sound, images and recorded signals.**

[![Stars](https://img.shields.io/github/stars/PCTestAdmin/SEA?style=flat-square&logo=github)](https://github.com/PCTestAdmin/SEA/stargazers)
[![CI](https://github.com/PCTestAdmin/SEA/actions/workflows/test.yml/badge.svg)](https://github.com/PCTestAdmin/SEA/actions/workflows/test.yml)
[![Version](https://img.shields.io/badge/version-0.35.1-0e9fbd?style=flat-square)](pyproject.toml)
[![MIT](https://img.shields.io/badge/license-MIT-2bbfa8?style=flat-square)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-64748b?style=flat-square)](https://modelcontextprotocol.io/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Platforms](https://img.shields.io/badge/CI-Windows%20%7C%20macOS%20%7C%20Linux-0e9fbd?style=flat-square)](https://github.com/PCTestAdmin/SEA/actions)

[Quick start](#quick-start) · [Showcases](#showcase) · [How it works](#how-it-works) · [Capabilities](#capabilities) · [Docs](#documentation) · [FAQ](#faq)

</div>

---

Give your agent a recording and ask **what happened, when it happened, and how it can be verified.** Or ask it to find a compelling short clip with a natural beginning, a meaningful ending and engaging visuals.

SEA connects your existing AI to local perception and media-editing tools. It measures signals, navigates time, exposes images and audio on demand, and keeps bulky evidence out of the model's context. The agent interprets the evidence. SEA does not replace it.

> [!NOTE]
> SEA is an early open-source project. The core engine requires no model weights, account or API key. Optional speech and vision providers require local weights. See [CI](https://github.com/PCTestAdmin/SEA/actions) for verified builds; real-world editorial quality and actual model-token savings still need independent benchmarks.

## Quick start

**Requirements:** Python 3.10+, Git, FFmpeg and FFprobe on PATH.

### Connect your agent (MCP)

Install SEA into a persistent environment:

```bash
git clone https://github.com/PCTestAdmin/SEA.git
cd SEA
python -m pip install .
```

Create a dedicated local media directory, close your MCP client and preview setup:

```bash
sea doctor
sea setup --client claude-desktop --media-root "/absolute/path/to/media" --profile video
```

Review the preview, then repeat the setup command with `--apply`. Restart the client. For Cursor use `--client cursor`; omit `--profile video` for the full tool set. An existing different SEA entry needs explicit `--replace`. Claude Desktop default config detection is available on Windows and macOS; use `--config` elsewhere with a compatible JSON config.

[Installation, updates and troubleshooting](docs/installation.md)

<details>
<summary><strong>Manual MCP registration (including other compatible clients)</strong></summary>

Merge the entry into your existing MCP configuration and replace the absolute paths. The interpreter must be the one where SEA is installed.

```json
{
  "mcpServers": {
    "sea": {
      "command": "/absolute/path/to/python",
      "args": ["-m", "sea.server"],
      "env": {
        "SEA_MEDIA_ROOTS": "/absolute/path/to/media",
        "SEA_MCP_PROFILE": "video"
      }
    }
  }
}
```

Set the profile to `full` for all tools. Client-specific configuration formats can differ.

</details>

### Try a real question

```text
Use SEA to find the most compelling short clip in my video.
Look for a strong hook, a complete thought and interesting visuals.
Give me the start and end times in seconds, verify both spoken
boundaries and show the evidence. Do not cut off words or sentences.
```

### Use SEA from your terminal (CLI)

```bash
# Set SEA_MEDIA_ROOTS to your authorized media directory first.
sea compact-video /absolute/path/to/video.mp4
sea analyze /absolute/path/to/video.mp4 --json
sea guided-workflows find-highlights
```

The CLI and MCP share the underlying analysis engine. Interactive video sessions and clip editing are currently MCP tools.

### Install the agent skill

```bash
npx skills add PCTestAdmin/SEA --skill sea-perception
```

Requires Node.js. The [skill](skills/sea-perception/SKILL.md) provides investigation instructions; it does not install the SEA MCP server.

### Update SEA

For a source installation, update the repository and reinstall using the same Python interpreter.

```bash
git pull
python -m pip install .
```

Restart the agent. A persistent isolated installation using `pipx install git+https://github.com/PCTestAdmin/SEA.git` is also supported. SEA is not published on PyPI yet. [Setup and update details](docs/installation.md)

## Showcase

<img src="docs/assets/sea-workflows.svg" width="100%" alt="SEA workflows: video highlight investigation, audiovisual event correlation and visual inspection. Schematic illustration.">

<table>
<tr>
<td width="50%" valign="top">
<h3>01 · Find the best moment</h3>
<p>Scan a recording, shortlist signal-rich clips, constrain cuts to complete timestamped sentences and inspect opening frames. The agent chooses the hook and payoff; export a reviewed MP4, vertical crop and SRT sidecar if requested.</p>
<a href="docs/highlights.md">Highlight workflow</a> · <a href="docs/clip-edit.md">Clip editing</a> · <a href="docs/captions.md">Captions</a>
</td>
<td width="50%" valign="top">
<h3>02 · Understand an entire video</h3>
<p>Navigate candidate scenes, audio observations and unknown ranges using a local investigation session. Inspect selected frames first, then request the evidence needed to explain what happened.</p>
<a href="docs/video-sessions.md">Sessions</a> · <a href="docs/video-perception.md">Video perception</a>
</td>
</tr>
<tr>
<td valign="top">
<h3>03 · Investigate a recording</h3>
<p>Find the time of a sound or visual change, compare spectral evidence, and check whether events appear close together. Separate measurements from possible causes.</p>
<a href="docs/investigation.md">Investigation</a> · <a href="docs/acoustics.md">Acoustics</a>
</td>
<td valign="top">
<h3>04 · Inspect what changed</h3>
<p>Compare screenshots, inspect regions, locate a known visual pattern or revisit similar-looking frames in a video. Optional local object detection and OCR extend the workflow.</p>
<a href="docs/images.md">Images</a> · <a href="docs/visual-search.md">Visual search</a>
</td>
</tr>
</table>

### SEA Debug · Turn a screen recording into a bug investigation

```text
Here is a screen recording of a bug in my app.
Find when the UI changed, read visible error messages, and show
the before/after evidence. Then inspect my code and help reproduce it.
```

Use `screen_debug` to scan small UI state changes, get timestamped changed regions and query visible diagnostic text at selected times using optional local Tesseract. SEA does not infer hidden clicks, keystrokes or code-level causes. The coding agent must inspect the actual project.

[Screen debugging guide](docs/screen-debug.md) · [Regression tests](tests/test_screen_debug.py)

### SEA Media Search · Find the words without watching everything

```text
Find where someone says "this changes everything" in this video,
or where the words "connection failed" appear on screen.
Return the matching timestamps and verify the relevant evidence.
```

`media_search` searches literal spoken phrases (optional local ASR) or sampled visible text (optional Tesseract), with bounded results and explicit coverage. Speech windows overlap to help recover phrases across page boundaries. The agent can verify matching excerpts instead of ingesting a complete transcript. Conceptual search still requires host reasoning.

[Media search guide](docs/media-search.md) · [Tests](tests/test_media_search.py)

### SEA Diff · Compare before and after

```text
Compare these two recordings of my app before and after the fix.
Tell me when the visible behavior differs, show the changed regions
and identify audio differences or unmatched time ranges.
```

`media_diff` compares aligned video/audio pages with explicit time offsets, compact changed ranges, peak regions and unknown coverage. Request an A/B/difference image only for a relevant sample. No new model dependency; the agent decides whether the difference is an actual regression.

[Media diff guide](docs/media-diff.md) · [Tests](tests/test_media_diff.py)

### Reproduce the evidence

<img src="docs/assets/sea-demo.svg" width="100%" alt="Synthetic six-second fixture: black, white with a 440 Hz tone, and black again.">

The controlled six-second fixture contains a black scene, a white scene with a 440 Hz tone from approximately 2–4 seconds, then black and quiet again. The test suite checks two cut candidates and 24 sampled frames at 4 fps. These are fixture measurements, not a real-world virality evaluation.

```bash
python examples/make_demo.py /absolute/path/to/media/demo.avi
```

[Fixture generator](examples/make_demo.py) · [Historical MP4 report](examples/demo-report.json) · [Adaptive review tests](tests/test_adaptive_frames.py) · [MP4 benchmark tests](tests/test_benchmark.py)

## How it works

```mermaid
flowchart LR
    A["Your AI agent"] <-->|MCP| B["SEA"]
    B --> C["Authorized local media"]
    C --> D["Measure & index"]
    D --> E["Compact evidence"]
    E --> B
    A --> F["Interpret & verify"]
    F --> G["Answer or approved export"]
```

**SEA measures; your agent reasons.** FFmpeg decodes the source, NumPy measures features and Pillow renders compact evidence. Video sessions keep measurement rows in RAM and expose only the requested findings. A source revision detects ordinary file changes; it is not a content hash. Optional persistent evidence reports support source SHA-256 verification.

## Built for limited context

| Mechanism | What it reduces |
| :--- | :--- |
| Lean video profile | 16 core tools instead of the full catalog; CI checks schema JSON size below 30% of full and 15 KB |
| Compact scan | 2–16 KB JSON output budget; default 6 KB |
| Adaptive frames | Controlled AVI/MP4 tests require under 25% of full contact-sheet pixels |
| Session & cache | Reuse local compact evidence instead of repeatedly decoding or echoing measurement pages |

These are engineering constraints and controlled-test comparisons, not measured LLM-token or billing savings. [Low-token guide](docs/low-token-video.md) · [Adaptive frames](docs/adaptive-review.md)

## Capabilities

| Area | What you can ask the agent to do |
| :--- | :--- |
| Media diff | Aligned before/after video and audio measurements, visual overlays, missing coverage |
| Media search | Literal spoken phrases and visible text, timestamped hits and explicit coverage |
| Screen recordings | Small UI changes, timestamped regions, selected diagnostic OCR and source-frame verification |
| Video | Navigate time, candidate cuts, decoded frame ordinals, sampled motion, audio excerpts and coverage gaps |
| Highlights & editing | Rank activity, use timestamped speech, review cuts, reframe selected motifs, export MP4 and SRT |
| Audio | Measure digital levels, frequencies, spectra, compare recordings |
| Images | OCR with optional Tesseract, region inspection, difference maps, template localization |
| Visual search & tracking | Find recurring appearances, track a selected patch; optional COCO/OWLv2 models |
| Motion & signals | Measure small image translations, inspect numeric CSV correlations, optional NASA JPL autoRIFT displacement |
| Evidence & memory | Opt-in baselines, timestamp indexes, content-addressed reports and source verification |

**[Full MCP tool catalog](docs/tool-catalog.md)** · [Agent workflows](docs/agent-workflows.md)

Supported formats include MP4, MOV, MKV, WebM, AVI, WAV, MP3, FLAC, M4A, OGG, OPUS, PNG, JPEG and numeric CSV. Decoder availability depends on FFmpeg. Core source files are limited to 2 GiB. Video measurements are sampled, not exhaustive semantic or native-frame inspection.

## Privacy by design

SEA processes explicitly authorized local media, does not initiate uploads and needs no cloud account. Requested tool results and images reach the MCP host and may be sent to its model provider. Dedicated storage/export directories and approval are required for persistent writes; files are not overwritten during clip export. Folder restrictions are not an OS sandbox.

## Roadmap

- [x] Local multimodal evidence and MCP/CLI
- [x] Bounded video sessions, adaptive frame selection and compact output
- [x] Highlight candidates, speech-boundary review, MP4 export, subject-guided crop and SRT sidecar
- [ ] More reliable speech/context review and automatic active-speaker tracking
- [ ] Real-world paired-agent benchmarks and measured token budgets
- [ ] Verified client integrations and easier installation
- [ ] Live sensor and depth perception

[Release history](CHANGELOG.md) · [Benchmark protocol](docs/reality-benchmark.md)

## FAQ

<details>
<summary><strong>Is SEA an AI model?</strong></summary>

No. SEA is a local tool layer for an existing AI. Core media measurements work without model weights. Speech transcription and some detection tools can use optional local models.

</details>

<details>
<summary><strong>Can SEA guarantee a viral clip or perfect sentence boundaries?</strong></summary>

No. SEA ranks measured activity and provides timestamps, speech evidence and selected visuals. The host must judge relevance, context and appeal, and verify actual speech. ASR and sampled times are approximate. A quiet but powerful statement may outrank a visually busy scene.

</details>

<details>
<summary><strong>Which agents can use SEA?</strong></summary>

Clients that support local MCP stdio servers can configure it manually. Guided JSON registration is implemented for Claude Desktop and Cursor. The SDK integration tests cover the protocol, not every client UI.

</details>

<details>
<summary><strong>Does SEA need internet access?</strong></summary>

Local measurements do not need internet. Installing dependencies or obtaining optional model weights may require connectivity; your chosen AI host may use the cloud.

</details>

<details>
<summary><strong>Can SEA analyze long videos?</strong></summary>

Yes, within file and duration limits. It uses bounded pages and continuation cursors. Whole-file sampled coverage is not proof that every frame was interpreted. The host must report missing evidence.

</details>

## Documentation

| Start here | Go deeper |
| :--- | :--- |
| [Installation & troubleshooting](docs/installation.md) | [Tool catalog](docs/tool-catalog.md) |
| [Highlight finder](docs/highlights.md) | [Clip editing](docs/clip-edit.md) · [Reframing](docs/reframe.md) · [Captions](docs/captions.md) |
| [Video sessions](docs/video-sessions.md) | [Scene navigation](docs/scene-navigation.md) · [Coverage audit](docs/video-coverage.md) · [Event relations](docs/event-relations.md) |
| [Video perception](docs/video-perception.md) | [Temporal index](docs/temporal-index.md) · [Visual search](docs/visual-search.md) |
| [Low-token workflow](docs/low-token-video.md) | [Adaptive review](docs/adaptive-review.md) · [Agent workflows](docs/agent-workflows.md) |
| [Audio & investigation](docs/acoustics.md) | [Investigation](docs/investigation.md) · [Survey](docs/survey.md) |
| [SEA Diff](docs/media-diff.md) | [Screen debugging](docs/screen-debug.md) |
| [SEA Media Search](docs/media-search.md) | [Visual search](docs/visual-search.md) |
| [SEA Debug](docs/screen-debug.md) | [Images](docs/images.md) · [Investigation](docs/investigation.md) |
| [Images & spatial](docs/images.md) | [Spatial analysis](docs/spatial.md) · [Tracking](docs/tracking.md) |
| [Optional local models](docs/video-understanding.md) | [Vision AI](docs/vision-ai.md) · [Open Vision](docs/open-vision.md) |
| [Motion and sensors](docs/micro-motion.md) | [Displacement](docs/displacement.md) · [Signals](docs/signals.md) |
| [Evidence & memory](docs/evidence.md) | [Memory](docs/memory.md) · [Benchmark](docs/reality-benchmark.md) |

## Contributing

Found a task that SEA makes easier? Share a reproducible case in an [issue](https://github.com/PCTestAdmin/SEA/issues) or [pull request](https://github.com/PCTestAdmin/SEA/pulls). Include the target type, your question, the evidence and the outcome. Do not post private recordings.

<details>
<summary><strong>Development checks</strong></summary>

```bash
python -m pip install .
python -m unittest discover -s tests -v
```

FFmpeg and FFprobe are required. Optional providers have separate CI smoke tests. See [Actions](https://github.com/PCTestAdmin/SEA/actions).

</details>

## License

[MIT](LICENSE). Use media you own or are authorized to analyze. Third-party model and tool licenses apply separately.

<div align="center">

**More evidence. Less guesswork.**  
[Star SEA](https://github.com/PCTestAdmin/SEA) · [Report an issue](https://github.com/PCTestAdmin/SEA/issues)

</div>
