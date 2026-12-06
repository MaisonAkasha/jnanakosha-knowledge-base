"""Theme pages and catalogue of Jñānakośa.

  python3 outils/theme.py dossier THEME        print the theme's fiches, numbered [F1], [F2]..., to write the page
  python3 outils/theme.py ecrire THEME page.md save the page ([Fn] references checked, list of sources added)
  python3 outils/theme.py catalogue            rebuild bibliotheque/CATALOGUE.md
  python3 outils/theme.py nouveau CLE "description"   add a theme

The pages themselves are written in French (Jñānakośa's data format); messages are in English.
"""
import re
import sys
from collections import Counter
from datetime import date

from commun import BIB, config, ecrire_a_refaire, lire_a_refaire, lire_index, sauver_config, slugify, themes

LIMITE = 150000  # characters shown to the agent for one theme; confiance 1 sources come first


def membres(theme):
    idx = lire_index()
    m = [(k, v) for k, v in idx.items() if theme in v["themes"]]
    return sorted(m, key=lambda kv: (kv[1]["confiance"], kv[1]["titre"] or "", kv[0]))


def extrait(fiche_md):
    t = (BIB / fiche_md).read_text(encoding="utf-8")
    res = re.search(r"## Résumé\n\n(.*?)\n\n## ", t, re.S)
    bloc = re.search(r"## Idées clés\n\n(.*?)(\n## |\n_Citations)", t, re.S)
    idees = re.findall(r"^- (.+)$", bloc.group(1), re.M) if bloc else []
    chiffres = re.findall(r"^- \*\*(.+?)\*\* : (.+)$", t, re.M)
    nuances = re.search(r"## Nuances et mises en garde\n\n(.*?)\n\n_", t, re.S)
    return (res.group(1).strip() if res else ""), idees, chiffres, (nuances.group(1).strip() if nuances else "")


def dossier(theme):
    if theme not in themes():
        sys.exit(f"Unknown theme: {theme}")
    ms = membres(theme)
    print(f"THEME: {theme} — {themes()[theme]}\n{len(ms)} fiches. Write the page with these sections: "
          "## L'essentiel / ## Points clés / ## Accords et différences entre sources / ## Nuances. "
          "Every statement carries its [Fn] references. Use only these fiches.\n")
    taille, coupees = 0, 0
    for n, (uid, v) in enumerate(ms, 1):
        res, ids, chf, nua = extrait(v["fiche"])
        bloc = (f"[F{n}] {v['titre']} — {v['auteur']}, confiance {v['confiance']}\nRésumé : {res}\nIdées : " + " | ".join(ids)
                + ("\nChiffres : " + " | ".join(f"{a} ({b})" for a, b in chf) if chf else "") + (f"\nNuances : {nua}" if nua else ""))
        if taille + len(bloc) > LIMITE:
            coupees += 1
            continue
        taille += len(bloc)
        print(bloc + "\n")
    if coupees:
        print(f"({coupees} lower-trust fiches not shown, for lack of room.)")


def ecrire(theme, page):
    if theme not in themes():
        sys.exit(f"Unknown theme: {theme}")
    ms = membres(theme)
    refs = {f"F{n}": v for n, (uid, v) in enumerate(ms, 1)}
    texte = open(page, encoding="utf-8").read()
    faux = sorted({m for m in re.findall(r"\[(F\d+)\]", texte) if m not in refs})
    texte = re.sub(r"\[(F\d+)\]", lambda m: m.group(0) if m.group(1) in refs else "", texte)
    texte = re.sub(r"^# .*\n", "", texte.strip())
    L = [f"# Thème : {theme}", "", f"_{themes()[theme]}. {len(ms)} sources. Page du {date.today()}, rédigée à partir des fiches : "
         "vérifier dans la source d'origine avant de citer._", "", texte.strip(), "", "## Sources", ""]
    for code, v in refs.items():
        L.append(f"- [{code}] {v['titre']} — {v['auteur']} · confiance {v['confiance']} · fiche `bibliotheque/{v['fiche']}` · source `sources/{v['source']}`")
    (BIB / "themes").mkdir(parents=True, exist_ok=True)
    (BIB / "themes" / f"{theme}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    ecrire_a_refaire(lire_a_refaire() - {theme})
    print(f"page: bibliotheque/themes/{theme}.md ({len(ms)} sources)" + (f" · unknown references removed: {', '.join(faux)}" if faux else ""))


def catalogue():
    c = config()
    idx = lire_index()
    par_theme = Counter(t for v in idx.values() for t in v["themes"])
    par_dossier = Counter(v["source"].rsplit("/", 1)[0] for v in idx.values())
    niveaux = c.get("confiance", {})
    L = [f"# Catalogue de Jñānakośa « {c.get('nom', '')} »", "", f"_{c.get('domaine', '')}. Mis à jour le {date.today()} : "
         f"{len({v['source'] for v in idx.values()})} sources, {len(idx)} fiches._", "",
         "## Comment chercher", "",
         "1. Ce catalogue → la page du thème (`themes/<theme>.md`) → les fiches citées → la source d'origine pour vérifier.",
         "2. Par mots-clés : `python3 outils/chercher.py \"ta question\"` ; familles de mots : ajouter `--large` ; essayer aussi des synonymes.",
         "3. Par mot exact : `grep -ril 'mot' sources bibliotheque/fiches` (ou `rg -i -l`).", "",
         "## Niveaux de confiance", ""]
    for k in ("1", "2", "3"):
        L.append(f"- **{k}** : {niveaux.get(k, '')}")
    L += ["", "## Thèmes", ""]
    for t, d in c.get("themes", {}).items():
        existe = (BIB / "themes" / f"{t}.md").exists()
        L.append(f"- [{t}](themes/{t}.md) — {d} ({par_theme.get(t, 0)} sources)" + ("" if existe else " · page pas encore écrite"))
    L += ["", "## Dossiers des sources", ""] + [f"- `sources/{d}` : {n} fiches" for d, n in sorted(par_dossier.items())]
    BIB.mkdir(exist_ok=True)
    (BIB / "CATALOGUE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"catalogue: bibliotheque/CATALOGUE.md ({len(idx)} fiches, {len(c.get('themes', {}))} themes)")


def nouveau(cle, desc):
    c = config()
    cle = slugify(cle)
    c.setdefault("themes", {})[cle] = desc
    sauver_config(c)
    print(f"theme added: {cle} — {desc}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["dossier"] and len(a) == 2:
        dossier(a[1])
    elif a[:1] == ["ecrire"] and len(a) == 3:
        ecrire(a[1], a[2])
    elif a[:1] == ["catalogue"]:
        catalogue()
    elif a[:1] == ["nouveau"] and len(a) == 3:
        nouveau(a[1], a[2])
    else:
        sys.exit(__doc__)
