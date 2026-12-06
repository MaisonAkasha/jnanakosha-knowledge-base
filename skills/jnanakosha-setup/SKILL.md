---
name: jnanakosha-setup
description: "Create the user's Jñānakośa: a local, free knowledge base of their own sources (books, courses, studies, videos, notes) in layers (map, themes, fiches, original sources) to write and fact-check from, then start the voice interview. Jñānakośa is a source library, separate from the user's project/memory system. Use when the user says /jnanakosha-setup, « crée ma Jñānakośa », « installe Jñānakośa », or wants a knowledge base of sources to write from."
---

# Create a Jñānakośa

Jñānakośa is a personal library on one field. The user puts their sources in it (books, PDFs, articles, audio, videos, notes). Their agent sorts them into 4 layers, then uses them to write in the user's voice and to fact-check claims, without inventing anything. Everything stays on the computer: no account, no paid service, no key.

Talk to the user in their language, simply, without jargon. If a technical word is unavoidable, explain it in a few words.

## 1. Check the computer

**Commands on each OS.** The commands below are written for macOS and Linux. On Windows (PowerShell): use `python` (or `py -3`) instead of `python3`, `$K = Get-Content "$HOME\.config\jnanakosha\path"` instead of `K=$(cat ~/.config/jnanakosha/path)`, and `cd $K`. All the tools are Python and behave the same on every OS.

- The kit: `cat ~/.config/jnanakosha/kit` gives its folder (written by `installer.sh` or `installer.ps1`). If missing, tell the user to run the install from the kit's README.
- A Jñānakośa already exists if `~/.config/jnanakosha/path` exists: say so and offer `/jnanakosha-add` instead of making another one.
- `python3 --version` must be 3.10 or later. Nothing else is required.
- `python3 "$KIT/template/outils/materiel.py"` shows the machine and the transcription plan. Explain it in one or two lines:
  - **macOS Apple silicon**: whisper.cpp built with Metal (GPU), model `turbo` by default (large-v3-turbo, 574 MB). Needs the Xcode command line tools (`xcode-select -p`; otherwise `xcode-select --install`).
  - **macOS Intel**: built for the CPU, model `base` (148 MB), or `small` (488 MB) with 8 cores or more.
  - **Linux**: built with CUDA when an NVIDIA GPU and the CUDA toolkit (`nvcc`) are there (model `turbo`), with Vulkan when the Vulkan SDK is there (model `small`), otherwise for the CPU. Without a compiler it uses the official prebuilt CPU binary. An NVIDIA GPU without the CUDA toolkit runs on the CPU: say that installing the toolkit makes transcription several times faster.
  - **Windows**: official prebuilt binaries, the CUDA version (735 MB) when an NVIDIA GPU is found (model `turbo`), otherwise the CPU version with OpenBLAS.
  - The user can always choose another model: `base`, `small`, `medium`, `turbo`, `large-v3-turbo`.
  - Engine and models go into `~/.local/share/jnanakosha-knowledge-base/`, never system-wide, no admin rights.
- **PDFs**: `pdftotext` if present, the built-in macOS reader, or pypdf installed once in a private venv (Windows, Linux). Scanned PDFs need text recognition first.
- **Formats without ffmpeg**: wav, mp3, flac everywhere; on macOS also m4a, aac, aiff, caf, mov, mp4, m4v. Anything else (webm, mkv, ogg, opus, avi, or video on Windows/Linux) needs `ffmpeg`, used automatically when installed.

## 2. A short interview

Follow the `grilling` skill if installed (numbered questions, your recommendation under each, the user answers « oui » to accept). Otherwise use the same format by hand. One round, these questions:

1. **Name** of the Jñānakośa (e.g. « Ma Jñānakośa yoga »).
2. **Field** in one sentence: what it covers, for whom.
3. **Where to put it**: recommend `~/jnanakosha`.
4. **Trust levels**: what counts as 1 (reference: their books, courses, own notes), 2 (serious), 3 (complement, more marketing). Offer a version suited to the field.
5. **Name authors in published texts?** Recommend « non » when sources are paid content the user rewrites in their words; « oui » for work that cites its sources (in-depth article, research).
6. **Themes**: offer 10 to 30 themes for this field, each with a short lowercase-dash key and a one-line description. The user removes, adds, renames. More can come later.
7. **Transcription model**: recommend `auto` (the best model for this machine, from step 1). Other choices: `base` (fast, small download), `small` (better French), `medium`, `turbo` (large-v3-turbo, best quality, for Apple silicon or an NVIDIA GPU), `large-v3-turbo` (unquantized, 1.6 GB).
8. **Online backup** (optional): a **private** GitHub repository so nothing is lost. Recommend « oui » if the user has GitHub, since sources are often bought content. It is the only thing that leaves the computer, and only if chosen.

## 3. Build the folder

With `KIT=$(cat ~/.config/jnanakosha/kit)` and `K` the chosen folder (refuse a folder that already has content, unless it is an existing Jñānakośa):

```bash
python3 "$KIT/template/outils/creer.py" "$K"
```

It creates the folders, copies the tools and `AGENTS.md`, writes `.gitignore`, copies the example settings to `$K/jnanakosha.json` and records the folder in `~/.config/jnanakosha/path`. It refuses a folder that already holds other files, and deletes nothing.

Fill in `$K/jnanakosha.json` (a copy of `$KIT/template/jnanakosha.example.json`) with the answers: `nom`, `domaine`, `langue`, `voix` (`my-voice`), `nommer_auteurs_en_public`, `modele_transcription`, `confiance` (texts of levels 1, 2, 3), `themes` (key → description).

Then:
- `cd "$K" && python3 outils/theme.py catalogue` (creates the empty map);
- `python3 outils/sens.py --installer`: turns on the optional **meaning index** (finds passages that say the same thing in other words, even in English for French sources). It is local and free: a private Python environment (about 160 MB) plus a 135 MB model, downloaded once. If no Python on the machine can run it, it says so and Jñānakośa keeps keyword search: tell the user in one line, it is not an error;
- `git init -q && git add -A && git commit -qm "Jñānakośa created"`;
- if a backup is wanted and `gh` is signed in: `gh repo create <name> --private --source . --push`. Always **private**. Without `gh`, explain how to do it later.

## 4. The voice

Run the `jnanakosha-voice` skill: the interview that creates the user's writing skill (`my-voice`). If they already have a writing skill, offer to reuse it: put its name in `"voix"` of `jnanakosha.json`.

## 5. First sources

Offer to add 2 or 3 trust-1 sources right away with `/jnanakosha-add` (a PDF, a link, a recording, a note). Jñānakośa is only useful from there.

## End

Sum up in a few lines:
- where Jñānakośa is;
- its themes;
- how to add (`/jnanakosha-add`);
- how to use it: `/jnanakosha écris un article sur…`, `/jnanakosha est-ce vrai que…`, `/jnanakosha <question>`.
