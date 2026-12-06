---
name: kosha-setup
description: "Create the user's Kośa: a local, free knowledge base of their own sources (books, courses, studies, videos, notes) in layers (map, themes, fiches, original sources) to write and fact-check from, then start the voice interview. Kośa is a source library, separate from the user's project/memory system. Use when the user says /kosha-setup, « crée ma Kośa », « installe Kośa », or wants a knowledge base of sources to write from."
---

# Create a Kośa

Kośa is a personal library on one field. The user puts their sources in it (books, PDFs, articles, audio, videos, notes). Their agent sorts them into 4 layers, then uses them to write in the user's voice and to fact-check claims, without inventing anything. Everything stays on the computer: no account, no paid service, no key.

Talk to the user in their language, simply, without jargon. If a technical word is unavoidable, explain it in a few words.

## 1. Check the computer

- The kit: `cat ~/.config/kosha/kit` gives its folder (written by `installer.sh`). If missing, tell the user to run the install from the kit's README.
- A Kośa already exists if `~/.config/kosha/path` exists: say so and offer `/kosha-add` instead of making another one.
- `python3 --version` (3.9 or later). Nothing else is required. Report, without blocking:
  - **Audio and video** are transcribed on this computer by whisper.cpp. On first use it builds itself (about 2 minutes, needs the Xcode command line tools: `xcode-select -p` must answer; otherwise `xcode-select --install`) and downloads a speech model (`base`, 148 MB; or `small`, 488 MB, better French, about 2.5 times slower). Everything goes into `~/.local/share/kosha-knowledge-base/`. To prepare it now: `python3 "$KIT/template/outils/transcrire.py" --installer`.
  - **PDFs** are read with the built-in macOS reader (built once with clang), or `pdftotext` if present. Scanned PDFs need text recognition first.
  - **Formats**: mp3, m4a, aac, wav, aiff, caf, flac, mov, mp4, m4v work out of the box. webm, mkv, ogg, opus and avi need `ffmpeg` (used automatically if present) or a conversion to mp4/m4a.

## 2. A short interview

Follow the `grilling` skill if installed (numbered questions, your recommendation under each, the user answers « oui » to accept). Otherwise use the same format by hand. One round, these questions:

1. **Name** of the Kośa (e.g. « Ma Kośa yoga »).
2. **Field** in one sentence: what it covers, for whom.
3. **Where to put it**: recommend `~/kosha`.
4. **Trust levels**: what counts as 1 (reference: their books, courses, own notes), 2 (serious), 3 (complement, more marketing). Offer a version suited to the field.
5. **Name authors in published texts?** Recommend « non » when sources are paid content the user rewrites in their words; « oui » for work that cites its sources (in-depth article, research).
6. **Themes**: offer 10 to 30 themes for this field, each with a short lowercase-dash key and a one-line description. The user removes, adds, renames. More can come later.
7. **Transcription model**: `base` (default, faster) or `small` (better French, slower, bigger download). Recommend `base` to start.
8. **Online backup** (optional): a **private** GitHub repository so nothing is lost. Recommend « oui » if the user has GitHub, since sources are often bought content. It is the only thing that leaves the computer, and only if chosen.

## 3. Build the folder

With `KIT=$(cat ~/.config/kosha/kit)` and `K` the chosen folder (refuse a folder that already has content, unless it is an existing Kośa):

```bash
mkdir -p "$K/sources" "$K/bibliotheque/themes" "$K/bibliotheque/fiches" "$K/tmp"
cp -R "$KIT/template/outils" "$K/" && cp "$KIT/template/AGENTS.md" "$K/"
printf 'tmp/\n__pycache__/\n.DS_Store\n' > "$K/.gitignore"
mkdir -p ~/.config/kosha && echo "$K" > ~/.config/kosha/path
```

Write `$K/kosha.json` on the model of `$KIT/template/kosha.example.json` with the answers: `nom`, `domaine`, `langue`, `voix` (`my-voice`), `nommer_auteurs_en_public`, `modele_transcription`, `confiance` (texts of levels 1, 2, 3), `themes` (key → description).

Then:
- `cd "$K" && python3 outils/theme.py catalogue` (creates the empty map);
- `git init -q && git add -A && git commit -qm "Kośa created"`;
- if a backup is wanted and `gh` is signed in: `gh repo create <name> --private --source . --push`. Always **private**. Without `gh`, explain how to do it later.

## 4. The voice

Run the `kosha-voice` skill: the interview that creates the user's writing skill (`my-voice`). If they already have a writing skill, offer to reuse it: put its name in `"voix"` of `kosha.json`.

## 5. First sources

Offer to add 2 or 3 trust-1 sources right away with `/kosha-add` (a PDF, a link, a recording, a note). Kośa is only useful from there.

## End

Sum up in a few lines:
- where Kośa is;
- its themes;
- how to add (`/kosha-add`);
- how to use it: `/kosha écris un article sur…`, `/kosha est-ce vrai que…`, `/kosha <question>`.
