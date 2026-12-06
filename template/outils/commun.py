"""Shared helpers for the Jñānakośa tools. The knowledge base is the parent folder of outils/.

Everything here is local and uses the Python standard library only.
"""
import json
import os
import re
import unicodedata
import sys
from pathlib import Path

# Accented text (Jñānakośa, French) must print on every console, including Windows code pages and pipes.
for _flux in (sys.stdout, sys.stderr):
    if hasattr(_flux, "reconfigure"):
        _flux.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
SOURCES = RACINE / "sources"
BIB = RACINE / "bibliotheque"
INDEX = BIB / "fiches.json"
A_REFAIRE = BIB / "themes-a-refaire.json"
CONFIG = RACINE / "jnanakosha.json"
TAILLE_PARTIE = 4000  # words: above this, a source is split into several units to summarise

# Position markers written into source texts: a PDF page, or a moment in a transcribed recording.
MARQUEUR = re.compile(r"<!-- (page|time) ([0-9:]+) -->")
DECOUPE = r"(?=<!-- (?:page|time) [0-9:]+ -->)"

# Where the local engines (whisper.cpp, the PDF reader) live: per user, never system-wide.
MOTEUR = Path(os.environ.get("JNANAKOSHA_HOME") or Path.home() / ".local" / "share" / "jnanakosha-knowledge-base")


def config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def sauver_config(c):
    CONFIG.write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def themes():
    return config().get("themes", {})


def slugify(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:90] or "sans-titre"


def norm(s):
    """Simplified text used to compare a quote with the original (case, apostrophes, spaces, position markers)."""
    s = unicodedata.normalize("NFKC", s).lower()
    for a, b in (("’", "'"), ("‘", "'"), ("«", '"'), ("»", '"'), ("“", '"'), ("”", '"'),
                 ("œ", "oe"), (" ", " ")):
        s = s.replace(a, b)
    s = MARQUEUR.sub(" ", s)
    s = re.sub(r"[^\w%'.,;:!?/+-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def entete(t):
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    meta = {}
    if m:
        for ligne in m.group(1).splitlines():
            k, _, v = ligne.partition(":")
            meta[k.strip()] = v.strip().strip('"')
    return meta, (t[m.end():] if m else t)


def lire_index():
    return json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {}


def ecrire_index(d):
    BIB.mkdir(exist_ok=True)
    INDEX.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def lire_a_refaire():
    return set(json.loads(A_REFAIRE.read_text(encoding="utf-8"))) if A_REFAIRE.exists() else set()


def ecrire_a_refaire(s):
    BIB.mkdir(exist_ok=True)
    A_REFAIRE.write_text(json.dumps(sorted(s), ensure_ascii=False), encoding="utf-8")


def confiance(meta):
    v = meta.get("confiance", "")
    return int(v) if v.isdigit() else 2


def lieu(marqueur_match):
    """'page 12' or 'time 00:12:30' from a position marker."""
    return f"{marqueur_match.group(1)} {marqueur_match.group(2)}"


def unites():
    """A unit is one source, or a ~4000-word part of a long source (cut between two pages, moments or paragraphs)."""
    out = []
    for f in sorted(SOURCES.rglob("*.md")):
        rel = f.relative_to(SOURCES).as_posix()
        meta, corps = entete(f.read_text(encoding="utf-8"))
        if len(corps.split()) <= TAILLE_PARTIE * 1.25:
            out.append((rel, rel, meta, corps))
            continue
        marque = bool(MARQUEUR.search(corps))
        morceaux = re.split(DECOUPE, corps) if marque else re.split(r"\n\s*\n", corps)
        part, n, mots = [], 1, 0
        for p in morceaux:
            part.append(p if marque else p + "\n\n")
            mots += len(p.split())
            if mots >= TAILLE_PARTIE:
                out.append((f"{rel}#partie-{n}", rel, meta, "".join(part)))
                part, n, mots = [], n + 1, 0
        if "".join(part).strip():
            out.append((f"{rel}#partie-{n}", rel, meta, "".join(part)))
    return out


def emplacement(texte, cit):
    """Find the quote word for word in the text; return 'page N', 'time hh:mm:ss', 'texte', or None if absent."""
    n_cit = norm(cit or "")
    if len(n_cit.split()) < 4:
        return None
    blocs = re.split(DECOUPE, texte)
    for bloc in blocs:
        if n_cit in norm(bloc):
            m = MARQUEUR.match(bloc)
            return lieu(m) if m else "texte"
    # A quote may straddle two pages or two moments: accept it if found in the whole text.
    if n_cit in norm(texte):
        return "texte"
    return None


def chemin_fiche(uid):
    return BIB / "fiches" / (uid[:-3] + ".md" if uid.endswith(".md") else uid.replace(".md#", "--") + ".md")
