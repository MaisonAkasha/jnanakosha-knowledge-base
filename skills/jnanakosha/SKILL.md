---
name: jnanakosha
description: "Query the user's Jñānakośa, a local library of knowledge sources (books, courses, studies, articles, videos, notes) organised in layers, to write an article, post, script or answer in the user's voice, or to fact-check a claim, using only those sources. Jñānakośa is a source library, not the user's project/memory system. Use when the user says /jnanakosha, « regarde dans Jñānakośa », « d'après mes sources », « d'après Jñānakośa », or « est-ce que c'est vrai que… » about Jñānakośa's field."
---

# Jñānakośa: write, answer, fact-check

`K=$(cat ~/.config/jnanakosha/path)`. Without this file there is no Jñānakośa yet: offer `/jnanakosha-setup`. Read `$K/jnanakosha.json`: name, field, trust levels, voice skill (`voix`), and `nommer_auteurs_en_public`. If `$K` has an online repository (`git -C "$K" remote` not empty), run `git -C "$K" pull -q` first.

Jñānakośa is a library of sources only. Do not mix it up with the user's projects, notes or memory folders: facts come from `$K`, nowhere else.

Talk to the user in their language, simply.

## Three uses

Infer the use from the request:
1. **Write** (article, post, carousel, script, newsletter, email, handout): the substance comes from Jñānakośa, the form from the voice skill.
2. **Answer** a question: a clear answer, in the user's voice, practical rule first.
3. **Fact-check** (« est-ce vrai que… »): a verdict first, then the explanation.
   - The verdict is one of: **Vrai**, **Faux**, **Ça dépend**, or **Jñānakośa n'en parle pas** (or the same in the user's language).
   - For « Ça dépend », give the conditions.
   - End with the accurate sentence, as the user could say it.

## Search: go down the layers, never reread everything

**Commands on each OS.** The commands below are written for macOS and Linux. On Windows (PowerShell): use `python` (or `py -3`) instead of `python3`, `$K = Get-Content "$HOME\.config\jnanakosha\path"` instead of `K=$(cat ~/.config/jnanakosha/path)`, and `cd $K`. All the tools are Python and behave the same on every OS.


1. `bibliotheque/CATALOGUE.md`: which themes cover the subject.
2. `bibliotheque/themes/<theme>.md`: the essentials, figures, and [Fn] references to fiches.
3. The fiches cited (`bibliotheque/fiches/…`), plus others found with the keyword search:
   - `python3 outils/chercher.py "<question>" -n 10`: over sources and fiches. The first line says the mode: « keywords + meaning index » (finds passages in other words and in the other language) or « keywords only »;
   - in « keywords only » mode, **run 2 or 3 searches**: the user's words, then synonyms and close terms, then the other language (French/English). `--large` catches word families (respir → respiration, respiratoire). In both modes, a figure or name is best found with keywords (`--mots`);
   - `'"exact phrase" other words'`: the quoted phrase must appear;
   - `--confiance 2`: leaves trust level 3 out; `--ou sources` or `--ou fiches`: one layer only; `--complet`: the whole ~300-word passage;
   - `grep -ril '<word>' sources bibliotheque/fiches`: exact word.
4. `sources/`: **before keeping a figure or a sentence, open the source at that place (page, or time in a recording) and check.** Fiches and themes are summaries and can misread. A transcript comes from local speech recognition: a figure heard in a recording is checked twice, and flagged to the user when it sounds doubtful.

Search **each** claim before writing it, including every new term the user adds along the way.

## Write

- **Load the voice skill** named in `jnanakosha.json` (`my-voice` by default) and follow it fully: tone, words, form, format, « Corrections apprises ». If it does not exist, write simply and offer `/jnanakosha-voice`.
- **Jñānakośa only.** Every fact, figure, threshold or example comes from Jñānakośa. Never general knowledge, the web or memory, even flagged as such.
- **A point without a source is not written.** Tell the user clearly what is missing, and offer to add it with `/jnanakosha-add`.
- **Rephrase, never copy**: sources are often paid content. A short quote only if the user asks for it, and checked in the source.
- **Sources that differ**: trust 1 comes first. In the text, do not write « opinions differ ». Explain what it depends on (level, context, special case) in an « À comprendre » box, then give the practical rule.
- **Author names**: if `nommer_auteurs_en_public` is `false`, no author or source title in the text: it is written as the user's own method. Otherwise cite them as the user wishes.
- **At the end**, separate from the text: a « Sources » list for the user only (title, link or file, page or time, trust level). It is for checking and is not published.

## Learn from each use

- When the user corrects the form of a text (a word, a tone, a length), add a dated line to « Corrections apprises » in the voice skill. Tell them in one line.
- When they correct the substance, or bring a fact absent from Jñānakośa, offer to save it as a trust-1 note with `/jnanakosha-add`, so the next answer takes it into account.
- Never modify `sources/` yourself.
