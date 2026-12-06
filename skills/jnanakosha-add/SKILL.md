---
name: jnanakosha-add
description: "Add sources to the user's Jñānakośa knowledge base (PDF, e-book, web page, audio, video, text, note): local transcription with whisper.cpp, fiches with quotes checked word for word, then the themes touched and the map are redone. Jñānakośa is a source library, separate from the user's project/memory system. Use when the user says /jnanakosha-add, « ajoute ça à Jñānakośa », « mets à jour Jñānakośa », or drops files or links to add as sources."
---

# Add to Jñānakośa

`K=$(cat ~/.config/jnanakosha/path)`. Without this file there is no Jñānakośa yet: run `jnanakosha-setup`. Every command runs in `$K`. Original texts are never modified. Everything runs on this computer: sources and recordings never leave it.

## 1. What is added

**Commands on each OS.** The commands below are written for macOS and Linux. On Windows (PowerShell): use `python` (or `py -3`) instead of `python3`, `$K = Get-Content "$HOME\.config\jnanakosha\path"` instead of `K=$(cat ~/.config/jnanakosha/path)`, and `cd $K`. All the tools are Python and behave the same on every OS.


For each item, determine these 4 things, and ask only what is unclear:
- **the type**: PDF, link, audio or video, pasted text, folder of files;
- **the title**;
- **the author**;
- **the trust level**, with the definitions of levels 1, 2 and 3 read in `jnanakosha.json`. A note or correction from the user is 1.

Pasted text in the conversation: first write it to `tmp/<title>.md`.

## 2. Put the source in `sources/`

```bash
python3 outils/ajouter.py --pdf "<file.pdf>" --titre "<title>" --auteur "<author>" --confiance 1
python3 outils/ajouter.py --url "<link>" --confiance 2           # title and author read from the page if absent
python3 outils/ajouter.py --texte "tmp/<f>.md" --titre "<title>" --auteur "<the user>" --dossier notes --confiance 1
python3 outils/ajouter.py --media "<talk.m4a or video.mp4>" --titre "<title>" --auteur "<author>" [--langue fr] [--modele auto|base|small|medium|turbo|large-v3-turbo]
```
- `--remplacer` redoes a source that already exists, for example a new edition of a book.
- **Audio and video** are transcribed locally by whisper.cpp, with the model chosen for this machine (`modele_transcription` in `jnanakosha.json`, `auto` by default; `python3 outils/transcrire.py --verifier` shows the plan). The first time, it builds or downloads the engine (1 to 2 minutes) and downloads the model: tell the user before. Measured on a 2018 Intel MacBook Pro (4 cores, CPU): `base` about 8 times faster than real time (1 hour ≈ 8 minutes), `small` about 2.7 times (1 hour ≈ 22 minutes). Apple silicon and NVIDIA GPUs are much faster. For a long recording, run it in the background and say how long it will take. The transcript carries a `<!-- time hh:mm:ss -->` marker every ~2 minutes, so quotes point to a moment.
  - Without ffmpeg: wav, mp3, flac work everywhere; on macOS also m4a, aac, aiff, caf, mov, mp4, m4v. Anything else (webm, mkv, ogg, opus, avi, or video on Windows/Linux) needs `ffmpeg`, used automatically when installed, or a conversion to mp3. Say so instead of failing silently.
  - Speech recognition makes mistakes (names, numbers, technical words). Tell the user the transcript is automatic; fix nothing in `sources/`, add a correction note if needed.
- A scanned PDF, without text, is refused. Say so, and offer text recognition (OCR) before adding it again.
- A page behind a login cannot be read: ask for a copy-paste or a PDF.
- For a YouTube or online video, ask for the file or the transcript. Download nothing without the user's agreement.

## 3. Write the fiches

`python3 outils/etat.py` lists the units to summarise. A long source is cut into parts of about 4000 words: each part has its UID (`livres/x/title.md#partie-2`).

For each unit:
1. `python3 outils/etat.py lire "<UID>"`. Read **all** of the text.
2. Write `tmp/fiche.json` in the format described at the top of `outils/fiche.py` (keys in French, content in the user's language):
   - a summary of 5 lines at most;
   - the key ideas, one sentence each, with the exact quote that proves it (8 to 35 words, **copied character for character**, without the `<!-- page -->` or `<!-- time -->` markers);
   - the exact figures, never rounded, each with a quote that contains the figure;
   - the nuances and conditions given by the author;
   - 1 to 5 themes **taken from `jnanakosha.json`**;
   - the level;
   - 5 to 12 keywords, including synonyms and the English or French equivalent of key terms (this is what makes the keyword search find the fiche).

   About one idea per 350 words, 15 at most. Invent nothing, generalise nothing beyond the text. A sales page or a table of contents gives empty lists and a summary that says so.
3. `python3 outils/fiche.py "<UID>" tmp/fiche.json`. The tool checks every quote in the original text and removes the ones it cannot find.
   - If it reports a quote not found: copy the exact passage and rerun once. Otherwise leave the idea without a quote.
   - If it reports a missing theme, two choices: create it (`python3 outils/theme.py nouveau <key> "description"`) if it will come back often, or take the closest one.

**Many units**: above about 10, split them between sub-agents if available, for example 5 units each, with these same instructions. Above about 50 units, warn the user first: it takes time and uses their subscription. Offer to start with trust-1 sources.

## 4. Redo the themes touched

`python3 outils/etat.py` gives the « Themes to redo » list. For each:
1. `python3 outils/theme.py dossier <theme>` prints its fiches numbered [F1], [F2]…
2. Write `tmp/theme.md` with these 4 sections, no main title:
   - `## L'essentiel`: 8 to 15 lines;
   - `## Points clés`: concrete rules, with the exact figures of the fiches, grouped by `###` if useful;
   - `## Accords et différences entre sources`: who says the same thing, who nuances, and why (level, context, era);
   - `## Nuances`.

   Every statement carries its references `[F3][F7]`. Nothing that does not come from the fiches. Trust 1 comes first, and what comes only from trust 3 is flagged.
3. `python3 outils/theme.py ecrire <theme> tmp/theme.md`. The tool removes references that do not exist and adds the list of sources.

## 5. Finish

- `python3 outils/theme.py catalogue`.
- `python3 outils/chercher.py --indexer`: refreshes the meaning index (and turns it on if it can be installed). If it reports that the index is unavailable here, keyword search is used: nothing to do.
- `git add -A && git commit -qm "Added: <titles>"`, then `git push -q` if there is an online repository (`git remote` not empty).
- `tmp/` is ignored by git: leave its files, they are overwritten next time. To clear it, move them to the Bin (`trash tmp/*` on macOS 14 or later), never delete them for good.

Short report to the user:
- what was added (for a recording: its length and how long the transcription took);
- the number of fiches, and how many quotes were checked out of how many proposed;
- the themes redone;
- what could not go in, and why.

## Rules

- Never rewrite a file of `sources/`. To correct or complete, add a note from the user (`--dossier notes --confiance 1`): the fiches will show both.
- Never copy a key, a password or personal data from the conversation into Jñānakośa.
- A quote not checked by `fiche.py` must never appear as a quote.
