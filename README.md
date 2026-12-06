# Jñānakośa: a local knowledge base for AI agents (Claude Code, Codex)

**Write from your own sources and fact-check claims, for free, privately, on your own computer.**

Jñānakośa (ज्ञानकोश): in Sanskrit, *jñāna* is knowledge and *kośa* a store or treasury (its first meaning is a sheath or casing, as in the five kośas of yoga; it also names collections of words, as in the classical lexicon Amarakośa). In Buddhist Sanskrit, *jñānakośa* is rendered in Chinese as 慧寶, "treasure of wisdom" (source: wisdomlib.org).

Jñānakośa turns your books, courses, studies, articles, videos and notes into a layered knowledge base that your AI agent reads before it writes. Local transcription with Whisper (whisper.cpp, on the GPU when there is one), local keyword search plus an optional local meaning index, no paid API, no account, no key. Works on macOS, Linux and Windows.

- `/jnanakosha écris un post sur …`: a text **in your voice**, built only on your sources;
- `/jnanakosha est-ce vrai que … ?`: a fact-check verdict (true, false, it depends, or "Jñānakośa doesn't cover it"), with its sources;
- `/jnanakosha <your question>`: a clear answer, with the practical rule.

Nothing is invented. Every figure comes from one of your sources, and the agent checks it in the original text before writing it. When something is missing, it tells you instead of guessing.

## Free and private by design

- **Your sources and recordings never leave your computer.** Audio and video are transcribed on your machine by [whisper.cpp](https://github.com/ggml-org/whisper.cpp); search runs on your files, and the optional meaning index runs a small embedding model on your machine.
- **No paid service, no API key.** The only downloads are the transcription engine and its speech model (the first time you add a recording), and the meaning-index model if you turn it on. Each file is pinned to an exact version and checked against a SHA-256 checksum. After that, nothing goes online.
- **Nothing installed system-wide, no admin password.** The engine lives in `~/.local/share/jnanakosha-knowledge-base/`.
- The only optional online step is a **private** GitHub backup of your Jñānakośa, if you choose it.

## How it works

```mermaid
flowchart LR
  A["Your sources<br/>PDF · links · audio · video · notes"] -->|/jnanakosha-add| B["Fiches<br/>summary, ideas, figures,<br/>quotes checked word for word"]
  B --> C["Theme pages<br/>essentials, key points, nuances"]
  C --> D["The map<br/>all themes"]
  V["Your voice<br/>my-voice skill"] --> W
  D -->|/jnanakosha| W["Article · post · script<br/>answer · fact-check"]
```

Jñānakośa is organised in **4 layers**, like a table of contents, chapters, notes and the book itself. The agent starts at the top and only goes down when the question needs it, never rereading everything:

| Layer | What it holds |
|---|---|
| 1. The map | The list of themes, the number of sources per theme, the trust levels |
| 2. Themes | One page per subject: the essentials, key figures, where sources agree or differ |
| 3. Fiches | One per source: summary, ideas with checked quotes and their page (or time in a recording), exact figures |
| 4. Sources | The original texts and transcripts, never modified |

Each source has a **trust level** you define yourself: **1** your references and own notes, **2** serious sources, **3** complements. When two sources differ, level 1 comes first.

Jñānakośa is a library of knowledge sources. It is not a project manager or a memory of your work: keep those elsewhere, so your agents never mix the two.

## Your voice

`/jnanakosha-voice` runs an in-depth interview, at least 20 questions on how you write (your samples, tone, form, words, convictions). It tests texts with you until you say "that's me", then creates your writing skill `my-voice`. Each time you correct a text, the correction is added to it.

## Install (once)

You need [Claude Code](https://claude.com/claude-code) (or Codex), `git` and Python 3.10 or later.

### macOS

1. Put this folder in `~/.agents/skills/jnanakosha-knowledge-base` (or anywhere you like).
2. Tell your agent "install Jñānakośa", or run `bash installer.sh`.
3. For audio and video: the Xcode command line tools (`xcode-select --install`), used once to build whisper.cpp. On Apple silicon it is built with Metal and uses the GPU.

### Linux

1. Same folder, then `bash installer.sh`.
2. For audio and video: a C++ compiler and make (the `build-essential` package on Debian/Ubuntu, from your package manager; optional, see below). With an NVIDIA GPU and the CUDA toolkit (`nvcc`), whisper.cpp is built with CUDA; with the Vulkan SDK (`glslc`), with Vulkan; otherwise for the CPU. Without a compiler, the official prebuilt CPU binary is used. `ffmpeg` (from your package manager) adds every audio and video format.

### Windows

1. Install Python from [python.org](https://www.python.org/downloads/windows/) (tick "Add python.exe to PATH").
2. Put this folder in `%USERPROFILE%\.agents\skills\jnanakosha-knowledge-base`, then in PowerShell: `powershell -ExecutionPolicy Bypass -File installer.ps1`. It creates directory junctions (no admin rights).
3. Audio and video use the official prebuilt whisper.cpp binaries: the CUDA build when an NVIDIA GPU is found, otherwise the CPU build with OpenBLAS. For video files, install `ffmpeg` (e.g. `winget install Gyan.FFmpeg`); wav, mp3 and flac work without it.

Then restart your agent and type `/jnanakosha-setup`. It asks a few questions (field, themes, trust levels), creates your Jñānakośa, offers the meaning index and starts the voice interview. The installers never overwrite a skill that is not their own.

## The 4 skills

| Skill | Role |
|---|---|
| `/jnanakosha-setup` | Creates your Jñānakośa and starts the voice interview |
| `/jnanakosha-voice` | Writing interview (20+ questions), creates your `my-voice` skill |
| `/jnanakosha-add` | Adds sources, writes the fiches, updates themes and the map |
| `/jnanakosha` | Writes, answers or fact-checks from Jñānakośa, in your voice |

## What runs locally, and how well

| Task | How | Notes |
|---|---|---|
| Transcription | whisper.cpp v1.9.6, chosen for your machine | macOS Apple silicon: built with Metal, model `turbo`. macOS Intel: CPU build, model `base` (`small` with 8+ cores). Linux: CUDA, Vulkan or CPU build (prebuilt binary without a compiler). Windows: official prebuilt CUDA or CPU/OpenBLAS binaries. Threads = physical cores. Any model can be chosen: `base` 148 MB, `small` 488 MB, `medium` 1.5 GB, `turbo` (large-v3-turbo, 5-bit) 574 MB, `large-v3-turbo` 1.6 GB. |
| Measured speed | 2018 Intel MacBook Pro, i5 4 cores, CPU | 2 min 37 s of French speech: `base` 19 s (≈ 8× real time, 1 h ≈ 8 min), `small` 58 s (≈ 2.7×, 1 h ≈ 22 min). Build: about 75 s. Apple silicon and NVIDIA GPUs are much faster. |
| Audio/video formats | macOS `afconvert`/`avconvert`, `ffmpeg` if present, whisper.cpp's own decoder | Everywhere: wav, mp3, flac. macOS also m4a, aac, aiff, caf, mov, mp4, m4v. Other formats, and video on Windows/Linux, need `ffmpeg`. |
| PDF | `pdftotext` if present, else the macOS PDFKit reader built once with clang, else pypdf in a private hash-pinned venv | Scanned PDFs need text recognition (OCR) first. |
| Keyword search | BM25, accents ignored, French and English, over sources and fiches | Always available. Returns ~300-word passages with page, time or word range. |
| Meaning index (optional) | multilingual-e5-small (MIT), ONNX 8-bit, run by onnxruntime in a private venv | Finds passages that say the same thing in other words, across French and English; combined with keywords. Turned on by `/jnanakosha-setup` when a Python on the machine has onnxruntime wheels (Apple silicon, Linux, Windows; on this Intel Mac it used macOS's own Python 3.9). Otherwise keyword search only, shown by `etat.py`. |

Downloads, once: whisper.cpp source 10 MB (or prebuilt binaries: 4 to 22 MB on CPU, 735 MB for Windows CUDA), the cmake build tool 57 MB only if cmake is missing (temporary), the speech model, and for the meaning index a 135 MB model plus about 160 MB of Python packages (onnxruntime, tokenizers, numpy) in a private folder.

## Good to know

- **Your purchased sources stay private.** They are for learning, and the agent rewrites everything in your words. If you back up online, use a private repository.
- **Automatic transcripts make mistakes** (names, numbers, technical words). Figures heard in a recording are double-checked; add a correction note when needed.
- **A big library takes time** to summarise (hundreds of sources). Start with your trust-1 sources.

## Credits

Jñānakośa is an adaptation of **[sanctuaire-kit](LICENSE) by Yves Huguet** (MIT license), whose design it keeps: the 4 layers, trust levels, the voice interview and the "nothing invented, quotes checked word for word" rule. The original used a paid API for transcription and meaning-based search; this edition replaces both with free local tools.

Adapted by Maison Akasha. License: MIT (see `LICENSE`, which keeps the original copyright notice).
