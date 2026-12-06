# Jñānakośa

A personal knowledge base of sources (books, courses, studies, articles, videos, notes), organised in layers so an agent can write and fact-check without inventing anything. Name, field, themes and trust levels are in `jnanakosha.json`. Jñānakośa is a library of sources, not a project or memory system: do not store tasks, plans or personal notes about work here unless they are a source.

## The layers (go down, never reread everything)

1. `bibliotheque/CATALOGUE.md`: the map (themes, number of sources, trust levels).
2. `bibliotheque/themes/<theme>.md`: the synthesis of one theme, with [Fn] references to its fiches.
3. `bibliotheque/fiches/`: one fiche per source (summary, ideas with quotes checked word for word and their page or time, exact figures, nuances). Index: `bibliotheque/fiches.json`.
4. `sources/`: the original texts. Never modified. A correction is added as a note (`sources/notes/`, trust 1).

## Tools (`python3 outils/<tool>.py`, Python 3.10+, macOS, Linux and Windows, all local)

- `ajouter.py`: adds a PDF, a web page, a text, or an audio/video file (transcribed locally by whisper.cpp).
- `transcrire.py`: the local transcription engine, picked for the machine (`--verifier`, `--installer`, `--modele`).
- `materiel.py`: what the machine has (OS, cores, GPU) and the transcription plan.
- `sens.py`: the optional local meaning index (`--installer`, `--etat`).
- `etat.py`: what is left to summarise; `etat.py lire UID` prints one unit.
- `fiche.py UID fiche.json`: saves a fiche and checks every quote in the original text.
- `theme.py dossier|ecrire|catalogue|nouveau`: theme pages and catalogue.
- `chercher.py "question"`: search over sources and fiches: keywords, plus the meaning index when installed (`--mots`, `--sens`, `--large`, `--indexer`).

## Rules

- Nothing outside Jñānakośa: a point without a source is not written; say so.
- Check the original source before quoting a figure or a sentence.
- Rephrase, never copy whole passages.
- Trust 1 first, trust 3 only as a complement.
- Skills: `/jnanakosha` (write, answer, fact-check), `/jnanakosha-add` (add sources), `/jnanakosha-voice` (the way to write).
