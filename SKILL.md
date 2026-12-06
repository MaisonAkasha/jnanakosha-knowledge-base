---
name: kosha-knowledge-base
description: "Installs Kośa, a free, private, local knowledge base for AI agents: the user's own sources (books, courses, studies, articles, videos, notes) sorted in layers (map, themes, fiches, originals) to write articles, posts and scripts in their voice, or fact-check a claim, using only those sources. Local transcription with whisper.cpp, local keyword search, no paid API. Distinct from the user's project/memory system. Adds 4 skills: /kosha-setup, /kosha-voice, /kosha-add, /kosha. Use when the user says « installe Kośa », kosha-knowledge-base, or wants a knowledge base of sources to write from."
---

# Kośa: install

This folder holds the whole kit: 4 skills in `skills/`, the knowledge-base template in `template/`, and `installer.sh`. Details for the user are in [README.md](README.md).

Talk to the user in their language, simply, without jargon.

## Install

1. Find this skill's folder: the one holding this `SKILL.md`. Call it `KIT`.
2. Run `bash "$KIT/installer.sh"`. It links the 4 skills for Claude Code and Codex, and records where the kit is (`~/.config/kosha/kit`).
   - If it reports that a skill with the same name already exists, show it to the user. Ask before rerunning with `--force`, which moves that skill to the Bin and replaces it.
3. Tell the user to restart their agent so it loads the new skills, then to type `/kosha-setup`.

Nothing is downloaded at install time. The transcription engine (whisper.cpp, pinned and checksum-verified) is built in `~/.local/share/kosha-knowledge-base/` the first time a recording is added.

## What each skill does

| Skill | Role |
|---|---|
| `/kosha-setup` | Creates the Kośa after a few questions (field, themes, trust levels), then starts the voice interview |
| `/kosha-voice` | Interview of 20+ questions, with the user's real texts, that creates their writing skill `my-voice` |
| `/kosha-add` | Adds PDFs, links, audio, video or notes, writes fiches with checked quotes, updates themes |
| `/kosha` | Writes, answers or fact-checks « est-ce vrai que… », only from Kośa, in the user's voice |

To update the kit later: `git pull` in this folder, then rerun `installer.sh`.
