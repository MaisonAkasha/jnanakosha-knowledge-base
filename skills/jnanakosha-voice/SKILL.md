---
name: jnanakosha-voice
description: "Interview in the grill-me style (at least 20 questions, with real text samples) that creates the user's writing skill `my-voice`, used by Jñānakośa (the user's local knowledge base of sources) for every text it writes. Use when the user says /jnanakosha-voice, « apprends ma façon d'écrire », « crée mon skill d'écriture », or after /jnanakosha-setup."
---

# Create the user's voice

Goal: a `my-voice` skill that writes like the user, so well that they could publish the text without touching it. Jñānakośa gives the substance (the facts), `my-voice` gives the form (tone, words, rhythm).

The interview is held in the user's language. The question bank and the skill template are in French: translate them on the fly if the user writes in another language.

## Method: grill-me

Follow the `grilling` skill if it is installed. Otherwise apply its method:
- **rounds** of numbered questions;
- under each question, **your recommendation** (`➡️`), drawn from the user's samples when you have them;
- word each question so that « oui » accepts your recommendation;
- wait for the answers before the next round;
- never ask what you can find yourself in their samples.

Question format:

```
❓ **Q4** - **Tutoiement** : tu tutoies ton lecteur ou tu le vouvoies ?

➡️ Tutoiement : tous tes posts disent « tu ».
```

Ask **at least 20 questions** in total, taken from [questions.md](questions.md), skipping the ones the samples already settle clearly (then say what you inferred, so the user confirms in one word). Count about 5 rounds.

## Steps

1. **Round 1, the material.** Ask for real texts: Instagram or LinkedIn posts, captions, articles, newsletters, video scripts, emails, messages to clients. Accept a paste, files, links, a screenshot. 5 to 15 samples are enough; more is better.
   - Links: read the page if a tool allows it. If the page needs a login (often Instagram), ask for a copy-paste.
   - If the user has not written anything yet: go straight to the questions on how they **want** to write, and ask for 2 or 3 texts by someone whose style they like (for analysis only, never copied into the skill).
2. **Analysis.** Before round 2, read all the samples and note:
   - sentence length;
   - openings and endings;
   - person (je, on, tu, vous);
   - punctuation, emojis, capitals;
   - recurring words and turns of phrase;
   - register, humour, structure.

   Show this analysis in 6 to 10 lines, then ask the questions. Your recommendations rest on it.
3. **Rounds 2 to 5.** Tone, form, words, substance, formats (see [questions.md](questions.md)).
4. **The test.** Write 2 short texts in the voice found, on a Jñānakośa subject (or its field): a post and the start of an article or script. Ask what sounds wrong, word by word. Fix and start again until the user says « c'est moi ». Each correction becomes a rule.
5. **The skill.** Write `~/.agents/skills/my-voice/SKILL.md` from the template [voice-template.md](voice-template.md). Also write `~/.agents/skills/my-voice/exemples.md` with their best texts, the ones they validated as « très moi ». Then make the skill visible to agents, without overwriting anything:
   ```bash
   mkdir -p ~/.claude/skills
   [ -e ~/.claude/skills/my-voice ] || ln -s ~/.agents/skills/my-voice ~/.claude/skills/my-voice
   ```
   If a `my-voice` skill (or `~/.claude/skills/my-voice`) already exists, show what changes and ask before replacing it; an old version goes to the Bin (`trash`), never deleted for good.
6. **Connect to Jñānakośa.** In `jnanakosha.json` (folder: `cat ~/.config/jnanakosha/path`), check that `"voix"` is `"my-voice"`.

## Rules

- The user's samples belong to them: keep them in `exemples.md`. A text by someone else is for analysis only and never goes into the skill.
- The skill states concrete, checkable rules (« phrases de 12 mots en moyenne, jamais plus de 25 »), not vague adjectives (« dynamique »).
- Keep `SKILL.md` under 150 lines; long samples go into `exemples.md`.
- End: tell the user that each time they correct a text, the correction is added to the « Corrections apprises » section of `my-voice`. Their voice gets sharper with every use.
