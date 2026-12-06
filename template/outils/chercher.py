"""Search Jñānakośa: original sources and fiches. Free and local.

  python3 outils/chercher.py "my question" [-n 10] [--confiance 2] [--ou tout|sources|fiches] [--complet]
  python3 outils/chercher.py "my question" --large      keywords also match word families (respir -> respiration...)
  python3 outils/chercher.py "\"exact phrase\" other words"   a quoted phrase must appear as written (accents ignored)
  python3 outils/chercher.py "my question" --mots       keywords only
  python3 outils/chercher.py "my question" --sens       meaning only (needs the meaning index)
  python3 outils/chercher.py --indexer                  turn on / refresh the optional meaning index (outils/sens.py)

Keyword search (always available, standard library only): accent-insensitive, French and English (stop words
dropped, plurals and common endings folded), ranked with BM25.
Meaning index (optional, local, see outils/sens.py): finds passages that say the same thing in other words, across
French and English. When it is installed, the default search combines both rankings (reciprocal rank fusion);
when it is not, the search is keywords only, and it is worth running 2 or 3 searches with synonyms.
Each result gives the source, where it is (page, time in a recording, or passage and word range) and a ~300-word
passage, to check before quoting.
"""
import argparse
import hashlib
import math
import re
import sys
import time
import unicodedata
from collections import Counter

import sens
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


def ident(p):
    return hashlib.sha1((p["chemin"] + "|" + p["ou"] + "|" + p["texte"]).encode("utf-8")).hexdigest()[:16]


def tous_passages(ou):
    ps = []
    if ou in ("tout", "sources"):
        ps += list(passages_sources())
    if ou in ("tout", "fiches"):
        ps += list(passages_fiches())
    for p in ps:
        p["id"] = ident(p)
    return ps


def par_mots(ps, termes, large):
    """BM25 scores {index: score} and the set of matched word stems (for the extract)."""
    docs = [Counter(mots(p["titre"] + " " + p["texte"])) for p in ps]
    longueurs = [sum(d.values()) for d in docs]
    moy = sum(longueurs) / len(longueurs) or 1
    vocab = set().union(*docs)
    familles = {}  # each query term -> the document words that count as a match (its word family with --large)
    for t in termes:
        if large and len(t) >= 4 and not t.isdigit():
            prefixe = t if len(t) <= 5 else t[: max(5, len(t) - 2)]
            familles[t] = {v for v in vocab if v.startswith(prefixe)} or {t}
        else:
            familles[t] = {t}
    N = len(ps)
    df = {t: sum(1 for d in docs if any(v in d for v in familles[t])) for t in termes}
    k1, b = 1.2, 0.75
    scores = {}
    for i, (d, L) in enumerate(zip(docs, longueurs)):
        s, trouves = 0.0, 0
        for t in termes:
            tf = sum(d.get(v, 0) for v in familles[t])
            if not tf:
                continue
            trouves += 1
            idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * L / moy))
        if s:
            scores[i] = s * (1 + trouves) / (1 + len(termes))  # favour passages holding more of the question's words
    return scores, set().union(*familles.values()) if familles else set()


def chercher(q, n, conf_max, ou, large, complet, mode):
    ps = tous_passages(ou)
    if not ps:
        sys.exit("Jñānakośa has no source yet (or none in this layer).")
    phrases = [re.sub(r"\s+", " ", sans_accents(x)) for x in re.findall(r'"([^"]+)"', q)]
    termes = list(dict.fromkeys(mots(q)))
    if not termes and mode != "sens":
        sys.exit("The question only has stop words: add the words that matter.")

    def garde(p):
        if p["confiance"] > conf_max:
            return False
        if phrases:  # a quoted phrase is required
            plat = re.sub(r"\s+", " ", sans_accents(p["texte"]))
            return any(ph in plat for ph in phrases)
        return True

    m_scores, cibles = par_mots(ps, termes, large) if mode != "sens" and termes else ({}, set())
    s_scores = {}
    if mode in ("auto", "sens"):
        sims = sens.scores(q, [{"id": p["id"], "texte": p["texte"]} for p in ps])
        if sims is None:
            if mode == "sens":
                print("(meaning index not available here: keywords instead. " + sens.etat() + ")")
                m_scores, cibles = par_mots(ps, termes, large)
            mode = "mots"
        else:
            s_scores = {i: sims.get(p["id"], 0.0) for i, p in enumerate(ps)}

    rang_m = [i for i in sorted(m_scores, key=lambda i: -m_scores[i]) if garde(ps[i])]
    rang_s = [i for i in sorted(s_scores, key=lambda i: -s_scores[i]) if garde(ps[i])][:50]
    if mode == "auto" and s_scores:
        print("(search: keywords + meaning index)")
        fusion = Counter()
        for rang in (rang_m, rang_s):
            for r, i in enumerate(rang):
                fusion[i] += 1 / (60 + r)
        classes = [(fusion[i] * 100, i) for i in sorted(fusion, key=lambda i: -fusion[i])]
    elif mode == "sens":
        print("(search: meaning index only)")
        classes = [(s_scores[i], i) for i in rang_s]
    else:
        print("(search: keywords only)")
        classes = [(m_scores[i] * (1 + sum(1 for ph in phrases if ph in sans_accents(ps[i]["texte"]))), i) for i in rang_m]

    if not classes:
        print("No passage found. Try synonyms, the other language (French/English), or --large.")
        return
    vus = Counter()
    for score, i in classes:
        p = ps[i]
        if vus[p["chemin"]] >= 2:  # at most 2 passages per file, to vary
            continue
        vus[p["chemin"]] += 1
        etiquette = "FICHE " if p["couche"] == "fiche" else ""
        texte = p["texte"] if complet else extrait(p["texte"], cibles)
        print(f"\n[{score:.2f}] {etiquette}{p['titre']} — {p['chemin']} ({p['ou']}, confiance {p['confiance']}/3)\n{texte}")
        n -= 1
        if n <= 0:
            break


def indexer():
    """Install the meaning index if possible, then index every passage of sources and fiches."""
    if not sens.pret() and not sens.installer():
        return
    ps = tous_passages("tout")
    debut = time.time()
    r = sens.scores("", [{"id": p["id"], "texte": p["texte"]} for p in ps])
    if r is not None:
        print(f"meaning index up to date: {len(ps)} passages ({time.time() - debut:.0f} s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="?")
    ap.add_argument("-n", type=int, default=10)
    ap.add_argument("--confiance", type=int, default=3, help="highest trust level kept (2 leaves level 3 out)")
    ap.add_argument("--ou", default="tout", choices=["tout", "sources", "fiches"], help="which layer to search")
    ap.add_argument("--large", action="store_true", help="keywords also match word families")
    ap.add_argument("--mots", action="store_true", help="keywords only")
    ap.add_argument("--sens", action="store_true", help="meaning index only (falls back to keywords if not installed)")
    ap.add_argument("--complet", action="store_true", help="print the whole ~300-word passage")
    ap.add_argument("--indexer", action="store_true", help="install (if possible) and refresh the meaning index")
    a = ap.parse_args()
    if a.indexer:
        indexer()
    elif a.question:
        chercher(a.question, a.n, a.confiance, a.ou, a.large, a.complet, "sens" if a.sens else "mots" if a.mots else "auto")
    else:
        ap.print_help()
