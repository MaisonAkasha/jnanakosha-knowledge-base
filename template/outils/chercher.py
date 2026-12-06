"""Search Jñānakośa by keywords: original sources and fiches. Free, local, standard library only.

  python3 outils/chercher.py "my question" [-n 10] [--confiance 2] [--ou tout|sources|fiches] [--complet]
  python3 outils/chercher.py "my question" --large      also matches word families (respir -> respiration, respiratoire...)
  python3 outils/chercher.py "\"exact phrase\" other words"   a quoted phrase must appear as written (accents ignored)

Accent-insensitive, French and English (stop words dropped, plurals and common endings folded).
Ranked with BM25 (term frequency weighted by rarity). Each result gives the source, where it is
(page, time in a recording, or passage and word range) and a ~300-word passage, to check before quoting.

There is no meaning-based (embedding) search in this local edition: to catch a passage that uses other
words, run 2 or 3 searches with synonyms and rephrasings, in French and in English. `--sens` is kept as an
alias of `--large` so older instructions still work; `--indexer` does nothing (no index to build).
"""
import argparse
import math
import re
import sys
import unicodedata
from collections import Counter

from commun import BIB, DECOUPE, MARQUEUR, SOURCES, entete, lieu, lire_index

VIDES = set("""
le la les un une des du de d l au aux et ou en a est sont pour par sur dans avec sans ce cet cette ces se sa son ses
leur leurs qui que qu quoi dont il elle ils elles on je j tu nous vous ne n pas plus moins tres comme mais donc car si y
quel quelle quels quelles faut peut etre avoir fait faire bien tout tous toute toutes mon ma mes ton ta tes notre nos
votre vos lui me m te t s c ca cela ceci aussi ainsi alors encore deja quand comment pourquoi entre vers chez sous
the of and to in is are was were be been for on at by with without this that these those it its as or not no from
an do does did what which who whom how why when where there their they them we you your our he she his her i my me
can could should would will may might than then so if into about also just only very more most such any all
""".split())

# Endings folded so that singular/plural and close forms meet. Longest first; the stem keeps at least 4 letters.
FINS = sorted("""
ements ement ations ation ateurs ateur atrices atrice ances ance ences ence ites ite ables able ibles ible
istes iste ismes isme euses euse eux ives ive ifs if iques ique ions aux ees ee es er ez s x e
ingly ing edly ed ies ness ments ment ly
""".split(), key=len, reverse=True)


def sans_accents(s):
    s = s.lower().replace("œ", "oe").replace("æ", "ae").replace("’", "'")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def racine(m):
    if len(m) <= 4 or m.isdigit():
        return m
    for f in FINS:
        if m.endswith(f) and len(m) - len(f) >= 4:
            return m[: -len(f)]
    return m


def mots(s):
    return [racine(m) for m in re.findall(r"[a-z0-9]+", sans_accents(s)) if m not in VIDES and len(m) >= 2]


def morceaux_300(lignes):
    """Group lines into ~300-word passages, cutting between sentences."""
    buf = []
    for ligne in lignes:
        for phrase in re.split(r"(?<=[.!?])\s+", ligne):
            buf.append(phrase)
            if len(" ".join(buf).split()) >= 300:
                yield " ".join(buf).strip()
                buf = []
    if buf:
        yield " ".join(buf).strip()


def passages_sources():
    for f in sorted(SOURCES.rglob("*.md")):
        rel = f.relative_to(SOURCES).as_posix()
        meta, corps = entete(f.read_text(encoding="utf-8"))
        conf = int(meta["confiance"]) if meta.get("confiance", "").isdigit() else 2
        titre = meta.get("titre", f.stem)
        mot_debut = 0
        num = 0
        for bloc in re.split(DECOUPE, corps):
            m = MARQUEUR.match(bloc)
            texte_bloc = MARQUEUR.sub("", bloc)
            for t in morceaux_300(texte_bloc.splitlines()):
                n_mots = len(t.split())
                if n_mots < 20:
                    mot_debut += n_mots
                    continue
                num += 1
                ou = lieu(m) if m else f"passage {num}, words {mot_debut + 1}-{mot_debut + n_mots}"
                mot_debut += n_mots
                yield {"couche": "source", "chemin": f"sources/{rel}", "cle": rel, "titre": titre, "ou": ou,
                       "confiance": conf, "texte": t}


def passages_fiches():
    dossier = BIB / "fiches"
    if not dossier.exists():
        return
    conf_par_fiche = {v.get("fiche"): v.get("confiance", 2) for v in lire_index().values()}
    for f in sorted(dossier.rglob("*.md")):
        rel = f.relative_to(BIB).as_posix()
        t = f.read_text(encoding="utf-8")
        titre = (re.match(r"# (.+)", t) or [None, f.stem])[1]
        c = re.search(r"confiance (\d)/3", t)
        conf = conf_par_fiche.get(rel) or (int(c.group(1)) if c else 2)
        for section in re.split(r"\n(?=## )", t):
            nom = re.match(r"## (.+)", section)
            corps = re.sub(r"^## .+\n", "", section).strip()
            if len(corps.split()) < 5:
                continue
            yield {"couche": "fiche", "chemin": f"bibliotheque/{rel}", "cle": rel, "titre": titre,
                   "ou": f"section {nom.group(1) if nom else 'header'}", "confiance": conf, "texte": corps}


def extrait(texte, cibles, taille=700):
    """~700 characters around the first word of the question found in the passage."""
    if len(texte) <= taille:
        return texte
    for m in re.finditer(r"\w+", texte):
        if racine(sans_accents(m.group())) in cibles:
            debut = max(0, m.start() - taille // 3)
            fin = min(len(texte), debut + taille)
            return ("..." if debut else "") + texte[debut:fin].strip() + ("..." if fin < len(texte) else "")
    return texte[:taille] + "..."


def chercher(q, n, conf_max, ou, large, complet):
    ps = []
    if ou in ("tout", "sources"):
        ps += list(passages_sources())
    if ou in ("tout", "fiches"):
        ps += list(passages_fiches())
    if not ps:
        sys.exit("Jñānakośa has no source yet (or none in this layer).")
    phrases = [sans_accents(x) for x in re.findall(r'"([^"]+)"', q)]
    termes = list(dict.fromkeys(mots(q)))
    if not termes:
        sys.exit("The question only has stop words: add the words that matter.")

    docs = [Counter(mots(p["titre"] + " " + p["texte"])) for p in ps]
    longueurs = [sum(d.values()) for d in docs]
    moy = sum(longueurs) / len(longueurs) or 1
    vocab = set().union(*docs)

    # Each query term -> the document words that count as a match (itself, or its word family with --large).
    familles = {}
    for t in termes:
        if large and len(t) >= 4 and not t.isdigit():
            prefixe = t if len(t) <= 5 else t[: max(5, len(t) - 2)]
            familles[t] = {v for v in vocab if v.startswith(prefixe)} or {t}
        else:
            familles[t] = {t}
    cibles = set().union(*familles.values())

    N = len(ps)
    df = {t: sum(1 for d in docs if any(v in d for v in familles[t])) for t in termes}
    k1, b = 1.2, 0.75
    classes = []
    for p, d, L in zip(ps, docs, longueurs):
        s, trouves = 0.0, 0
        for t in termes:
            tf = sum(d.get(v, 0) for v in familles[t])
            if not tf:
                continue
            trouves += 1
            idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * L / moy))
        if not s:
            continue
        s *= (1 + trouves) / (1 + len(termes))  # favour passages that hold more of the question's words
        if phrases:
            plat = re.sub(r"\s+", " ", sans_accents(p["texte"]))
            presentes = sum(1 for ph in phrases if re.sub(r"\s+", " ", ph) in plat)
            if not presentes:
                continue  # a quoted phrase is required
            s *= 1 + presentes
        if p["confiance"] <= conf_max:
            classes.append((s, p))
    classes.sort(key=lambda x: -x[0])

    if not classes:
        print("No passage holds these words. Try synonyms, the other language (French/English), or --large.")
        return
    vus = Counter()
    for score, p in classes:
        if vus[p["chemin"]] >= 2:  # at most 2 passages per file, to vary
            continue
        vus[p["chemin"]] += 1
        etiquette = "FICHE " if p["couche"] == "fiche" else ""
        texte = p["texte"] if complet else extrait(p["texte"], cibles)
        print(f"\n[{score:.2f}] {etiquette}{p['titre']} — {p['chemin']} ({p['ou']}, confiance {p['confiance']}/3)\n{texte}")
        n -= 1
        if n <= 0:
            break


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="?")
    ap.add_argument("-n", type=int, default=10)
    ap.add_argument("--confiance", type=int, default=3, help="highest trust level kept (2 leaves level 3 out)")
    ap.add_argument("--ou", default="tout", choices=["tout", "sources", "fiches"], help="which layer to search")
    ap.add_argument("--large", action="store_true", help="match word families too")
    ap.add_argument("--sens", action="store_true", help="alias of --large (no embeddings in the local edition)")
    ap.add_argument("--complet", action="store_true", help="print the whole ~300-word passage")
    ap.add_argument("--indexer", action="store_true", help="no-op: keyword search needs no index")
    a = ap.parse_args()
    if a.indexer:
        print("Nothing to index: the local edition searches the files directly.")
    elif a.question:
        if a.sens:
            print("(local edition: no meaning-based search; using --large word families. "
                  "Also try synonyms and the other language.)")
        chercher(a.question, a.n, a.confiance, a.ou, a.large or a.sens, a.complet)
    else:
        ap.print_help()
