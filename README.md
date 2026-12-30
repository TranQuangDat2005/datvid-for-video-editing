<p align="center">
  <img src="./media/datvid-logo.png" alt="DatVid logo" width="180"/>
</p>

<h1 align="center">🎬 DatVid</h1>

<p align="center"><strong><em>Plan the cut before you render it.</em></strong></p>

<p align="center">
    <strong>Turn a script and raw footage into a captioned MP4. Plan the edit with Codex, Claude Code, or Gemini CLI, then transcribe and render on your machine.</strong>
</p>

<p align="center">
    <a href="https://github.com/TranQuangDat2005/datvid-for-video-editing/stargazers"><img src="https://img.shields.io/github/stars/TranQuangDat2005/datvid-for-video-editing?style=social" alt="GitHub stars"/></a>
    <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"/></a>
    <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-345678" alt="Windows, Linux and macOS"/>
</p>

---

## Table of Contents

- [✨ Highlights](#-highlights)
- [🤔 What is Script-Driven Editing?](#-what-is-script-driven-editing)
- [⚡ Get Started](#-get-started)
- [🤖 Supported AI Agents](#-supported-ai-agents)
- [🔧 CLI Reference](#-cli-reference)
- [🎞️ Editing Workflow](#editing-workflow)
- [📦 Prerequisites](#-prerequisites)
- [💬 Support](#-support)

## ✨ Highlights

- **Review the edit on paper.** Inspect the timeline, transcript, and shot list before rendering.
- **Choose an agent for each step.** Use one agent throughout or assign planning and timing to different agents.
- **Keep media processing local.** Whisper transcribes speech, Remotion composes scenes, and FFmpeg processes the output.
- **Compare cuts.** Each new render gets its own folder with a video and review checklist.
- **Pick up where you left off.** Run `datvid status` to see what needs attention next.

## 🤔 What is Script-Driven Editing?

Imagine cutting a workshop recap. You want to open with the finished product, show the instructor explaining one technique, and end with the group photo.

Your **script** sets that order. Your **editing rules** describe what stays consistent across shots, such as vertical framing, original audio, and Vietnamese captions. DatVid turns both into a timeline and a plan that maps each shot to a source file.

The bundled renderer supports sequential cuts, still images, titles, captions, volume adjustments, and **contain** or **cover** framing.

## ⚡ Get Started

### 1. Install DatVid

From the root of this repository, install the CLI with [uv](https://docs.astral.sh/uv/).

```sh
uv tool install --python 3.11 .
datvid --version
```

If your terminal cannot find `datvid`, run `uv tool update-shell` and reopen it.

### 2. Create your first video project

Open a terminal in the folder where you keep your videos. Choose your agent with `--ai`.

```sh
datvid init workshop-recap --ai codex
cd workshop-recap
datvid agent login codex
datvid doctor
```

DatVid checks for missing tools during setup. Review the installation prompts or add `--install-tools` to approve all downloads up front. The model, browser, and dependencies can take several gigabytes.

### 3. Describe your editing rules

```sh
datvid run --prompt "Create a vertical 9:16 workshop recap. Keep the original speech, add Vietnamese captions, and use straight cuts."
```

At **WAIT_USER**, review `script/constitution.md`, copy your clips and photos into `src/`, and fill in `script/overal-script.md`. Use the actual filenames from your project.

```text
Open with a close-up of the finished bowl from reveal.mp4.
Cut to the instructor explaining the technique in demo.mp4.
End on group.jpg with the title “Workshop Phú Quý”.
```

### 4. Approve the script and render

```sh
datvid resume --approve
```

DatVid works through the remaining steps until it needs your input. The first cut and its checklist live together.

```text
output/
└── v01/
    ├── video.mp4
    └── quality-check.md
```

### 5. Review the cut

At **WAIT_QC**, watch the full video with sound. Check shot order, framing, speech, and caption timing. Record a timecode and evidence for each scene in `quality-check.md`.

If a scene fails, record the issue and revise the edit. Once every check passes, mark each scene `PASS`, set `RESULT: PASS`, and submit your review with a note describing what you verified.

```sh
datvid done 6 "Verified shot order, original audio, and caption timing across all three scenes."
datvid status
```

## 🤖 Supported AI Agents

| Agent | Project option | Sign in |
| --- | --- | --- |
| Codex | `--ai codex` | `datvid agent login codex` |
| Claude Code | `--ai claude` | `datvid agent login claude` |
| Gemini CLI | `--ai gemini` | `datvid agent login gemini` |

For example, keep Codex as the default and use Claude Code for the video plan.

```sh
datvid agent set claude --step video-plan
datvid tools install --only agent --ai claude
datvid agent login claude
datvid run --dry-run
```

> **Privacy** — Your chosen provider may receive prompts, filenames, media metadata, transcripts, and planning documents. Check what you can share before using client footage. Use `--dry-run` to preview agent assignments without calling an agent.

## 🔧 CLI Reference

| Command | Purpose |
| --- | --- |
| `datvid init .` | Initialize the current directory |
| `datvid init --help` | List setup options and Whisper models |
| `datvid doctor` | Check the project toolchain |
| `datvid tools install --dry-run` | Preview tool installation |
| `datvid tools install` | Install missing project tools |
| `datvid agent list` | Show agent settings |
| `datvid agent set gemini` | Change the default agent |
| `datvid status` | Find the next step or review gate |
| `datvid resume` | Continue an interrupted run |
| `datvid resume --ai claude --step` | Run one step with a temporary agent override |

<a id="editing-workflow"></a>

## 🎞️ Editing Workflow

| Step | Who handles it | Output |
| --- | --- | --- |
| 0 · Define editing rules | AI agent | `script/constitution.md` |
| Approval | You | `script/overal-script.md` |
| 1 · Specify the timeline | AI agent | `script/timeline-spec.md` |
| 2 · Transcribe speech | Whisper and FFprobe | `script/transcript.json` |
| 3 · Plan the shots | AI agent | `script/plan.md` |
| 4 · Break down the edit | AI agent | `script/edit-task.md` |
| 5 · Render the cut | Remotion and FFmpeg | `output/v01/video.mp4` |
| 6 · Check the result | Technical checks and your review | `output/v01/quality-check.md` |

See the [workflow guide](./datvid/project/workflow.md) for details.

## 📦 Prerequisites

- **Python 3.11+** and **uv** for the installation above. Python 3.11 is recommended for Whisper.
- **Windows x64**, **Linux with glibc on x64 or arm64**, or **macOS on Intel or Apple Silicon**. Linux may require additional Chromium libraries and fonts.
- **Internet access** for downloads and authentication with your chosen AI provider.

DatVid reuses compatible tools on your PATH, including Node.js 22+ with npm, FFmpeg, and FFprobe. When moving projects between machines, reinstall dependencies locally. Leave `.datvid/tools/` and `node_modules/` on the original machine.

## 💬 Support

If setup fails, fix the reported dependency and retry `datvid init` with the same project path. For an existing project, start with `datvid doctor` and `datvid status`.

[Open an issue](https://github.com/TranQuangDat2005/datvid-for-video-editing/issues) with your operating system, DatVid version, command, and error message. Remove credentials and private project details before posting.
