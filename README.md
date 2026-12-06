# Jñānakośa: a local knowledge base for AI agents (Claude Code, Codex)

**Write from your own sources and fact-check claims, for free, privately, on your own computer.**

Jñānakośa (ज्ञानकोश): in Sanskrit, *jñāna* is knowledge and *kośa* a store or treasury (its first meaning is a sheath or casing, as in the five kośas of yoga; it also names collections of words, as in the classical lexicon Amarakośa). In Buddhist Sanskrit, *jñānakośa* is rendered in Chinese as 慧寶, "treasure of wisdom" (source: wisdomlib.org).

Jñānakośa turns your books, courses, studies, articles, videos and notes into a layered knowledge base that your AI agent reads before it writes. Local transcription with Whisper (whisper.cpp), local keyword search, no paid API, no account, no key.

- `/jnanakosha écris un post sur …`: a text **in your voice**, built only on your sources;
- `/jnanakosha est-ce vrai que … ?`: a fact-check verdict (true, false, it depends, or "Jñānakośa doesn't cover it"), with its sources;
- `/jnanakosha <your question>`: a clear answer, with the practical rule.

Nothing is invented. Every figure comes from one of your sources, and the agent checks it in the original text before writing it. When something is missing, it tells you instead of guessing.

## Free and private by design

- **Your sources and recordings never leave your computer.** Audio and video are transcribed on your machine by [whisper.cpp](https://github.com/ggml-org/whisper.cpp); search runs on your files with Python's standard library.
- **No paid service, no API key.** The only downloads are the whisper.cpp source code and one speech model, both pinned to an exact version and checked against a SHA-256 checksum, the first time you add a recording.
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

You need [Claude Code](https://claude.com/claude-code) (or Codex), `git` and `python3` (3.9+). For audio and video on a Mac: the Xcode command line tools (`xcode-select --install`), used once to build whisper.cpp.

1. Put this folder in `~/.agents/skills/jnanakosha-knowledge-base` (or anywhere you like).
2. Tell your agent "install Jñānakośa", or run `bash installer.sh`. It links the 4 skills for Claude Code and Codex. It never overwrites a skill that is not its own.
3. Restart your agent and type `/jnanakosha-setup`. It asks a few questions (field, themes, trust levels), creates your Jñānakośa and starts the voice interview.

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
| Audio and video transcription | whisper.cpp v1.9.6, model `base` (148 MB) or `small` (488 MB) | Built in about 1.5 minutes on first use. On a 2018 Intel MacBook Pro (i5, 4 cores): `base` ≈ 4× faster than real time (1 h ≈ 15 min), `small` ≈ 1.7× (1 h ≈ 35 min), better for French. Apple Silicon is much faster. |
| Audio/video formats | macOS `afconvert` / `avconvert` | mp3, m4a, aac, wav, aiff, caf, flac, mov, mp4, m4v. webm, mkv, ogg, opus, avi need `ffmpeg` (used automatically if present) or a conversion first. |
| PDF | `pdftotext` if present, else the macOS PDFKit reader built once with clang, else `pypdf` | Scanned PDFs need text recognition (OCR) first. |
| Search | Keyword search (BM25), accents ignored, French and English, over sources and fiches | Returns ~300-word passages with page, time or word range. No meaning-based search: the agent runs a few searches with synonyms instead. |

Downloads, once: whisper.cpp source 10 MB, the cmake build tool 57 MB (only if cmake is missing; kept in a temporary folder), model 148 MB (`base`) or 488 MB (`small`). Disk use afterwards: about 160 MB with `base`, 640 MB with both models.

## Good to know

- **Your purchased sources stay private.** They are for learning, and the agent rewrites everything in your words. If you back up online, use a private repository.
- **Automatic transcripts make mistakes** (names, numbers, technical words). Figures heard in a recording are double-checked; add a correction note when needed.
- **A big library takes time** to summarise (hundreds of sources). Start with your trust-1 sources.

## Credits

Jñānakośa is an adaptation of **[sanctuaire-kit](LICENSE) by Yves Huguet** (MIT license), whose design it keeps: the 4 layers, trust levels, the voice interview and the "nothing invented, quotes checked word for word" rule. The original used a paid API for transcription and meaning-based search; this edition replaces both with free local tools.

Adapted by Maison Akasha. License: MIT (see `LICENSE`, which keeps the original copyright notice).
