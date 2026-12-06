---
name: jnanakosha-knowledge-base
description: "Installs Jñānakośa, a free, private, local knowledge base for AI agents: the user's own sources (books, courses, studies, articles, videos, notes) sorted in layers (map, themes, fiches, originals) to write articles, posts and scripts in their voice, or fact-check a claim, using only those sources. Runs on macOS, Linux and Windows: local transcription with whisper.cpp (Metal, CUDA or Vulkan when available), local keyword search plus an optional local meaning index, no paid API. Distinct from the user's project/memory system. Adds 4 skills: /jnanakosha-setup, /jnanakosha-voice, /jnanakosha-add, /jnanakosha. Use when the user says « installe Jñānakośa », jnanakosha-knowledge-base, or wants a knowledge base of sources to write from."
---

# Jñānakośa: install

This folder holds the whole kit: 4 skills in `skills/`, the knowledge-base template in `template/`, `installer.sh` (macOS, Linux) and `installer.ps1` (Windows). Details for the user are in [README.md](README.md).

Talk to the user in their language, simply, without jargon.

## Install

1. Find this skill's folder: the one holding this `SKILL.md`. Call it `KIT`.
2. macOS or Linux: run `bash "$KIT/installer.sh"`. Windows: run `powershell -ExecutionPolicy Bypass -File "$KIT\installer.ps1"`. It links the 4 skills for Claude Code and Codex, and records where the kit is (`~/.config/jnanakosha/kit`).
   - If it reports that a skill with the same name already exists, show it to the user. Ask before rerunning with `--force` (`-Force` on Windows), which moves that skill aside (Bin, or `~/.config/jnanakosha/replaced/`) and replaces it.
3. Tell the user to restart their agent so it loads the new skills, then to type `/jnanakosha-setup`.

Nothing is downloaded at install time. The transcription engine (whisper.cpp, pinned and checksum-verified, built from source or official prebuilt binaries depending on the OS and GPU) goes into `~/.local/share/jnanakosha-knowledge-base/` the first time a recording is added; the optional meaning index is offered by `/jnanakosha-setup`.

## What each skill does

| Skill | Role |
|---|---|
| `/jnanakosha-setup` | Creates the Jñānakośa after a few questions (field, themes, trust levels), then starts the voice interview |
| `/jnanakosha-voice` | Interview of 20+ questions, with the user's real texts, that creates their writing skill `my-voice` |
| `/jnanakosha-add` | Adds PDFs, links, audio, video or notes, writes fiches with checked quotes, updates themes |
| `/jnanakosha` | Writes, answers or fact-checks « est-ce vrai que… », only from Jñānakośa, in the user's voice |

To update the kit later: `git pull` in this folder, then rerun the installer.
