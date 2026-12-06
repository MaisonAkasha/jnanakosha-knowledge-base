"""Save the fiche of a unit, after checking every quote word for word in the original text.

  python3 outils/fiche.py UID fiche.json

fiche.json, written by the agent after reading the unit (python3 outils/etat.py lire UID). Keys stay in French:
{
 "resume": "5 lines at most, faithful, nothing added",
 "idees": [{"idee": "one key idea in one sentence", "citation": "EXACT passage of the text, 8 to 35 words"}],
 "chiffres": [{"chiffre": "the figure as written", "contexte": "what it applies to", "citation": "exact passage that holds this figure"}],
 "nuances": ["conditions, exceptions, warnings given by the author"],
 "themes": ["1 to 5 keys taken from jnanakosha.json"],
 "niveau": "debutant | intermediaire | avance | tous",
 "mots_cles": ["5 to 12 words a reader would type to find this content"]
}
A quote that cannot be found is removed (the idea stays, without quote) and reported: the agent can fix it and rerun.
The fiche itself (headings, labels) is written in French, the format the theme and search tools read.
"""
import json
import re
import sys
from datetime import date

from commun import BIB, chemin_fiche, ecrire_a_refaire, ecrire_index, emplacement, lire_a_refaire, lire_index, themes, unites


def ecrire_md(uid, rel, meta, f, ok, tot):
    partie = f" ({uid.split('#')[1].replace('-', ' ')})" if "#" in uid else ""
    L = [f"# {meta.get('titre')}{partie}", "",
         f"- Source : `sources/{rel}`{partie}",
         f"- Auteur : {meta.get('auteur', '')} · confiance {meta.get('confiance', '2')}/3",
         f"- Lien ou fichier : {meta.get('source', '')}",
         f"- Niveau : {f.get('niveau', '')} · Thèmes : {', '.join(f.get('themes', []))}",
         f"- Mots-clés : {', '.join(f.get('mots_cles', []))}", "", "## Résumé", "", f.get("resume", "").strip(), "", "## Idées clés", ""]
    for i in f.get("idees", []):
        L.append(f"- {i.get('idee', '')}" + (f"\n  > « {i['citation']} » ({i['ou']})" if i.get("ou") else ""))
    if f.get("chiffres"):
        L += ["", "## Chiffres exacts", ""]
        for c in f["chiffres"]:
            L.append(f"- **{c.get('chiffre', '')}** : {c.get('contexte', '')}" + (f"\n  > « {c['citation']} » ({c['ou']})" if c.get("ou") else ""))
    if f.get("nuances"):
        L += ["", "## Nuances et mises en garde", ""] + [f"- {n}" for n in f["nuances"]]
    L += ["", f"_Citations vérifiées mot pour mot : {ok}/{tot}. Fiche du {date.today()}._", ""]
    sortie = chemin_fiche(uid)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text("\n".join(L), encoding="utf-8")
    return sortie.relative_to(BIB).as_posix()


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    uid, fichier = sys.argv[1], sys.argv[2]
    u = next((x for x in unites() if x[0] == uid), None)
    if not u:
        sys.exit(f"Unknown UID: {uid}")
    _, rel, meta, texte = u
    f = json.loads(open(fichier, encoding="utf-8").read())
    connus = themes()
    inconnus = [t for t in f.get("themes", []) if t not in connus]
    f["themes"] = [t for t in f.get("themes", []) if t in connus]

    ok = tot = 0
    rejets = []
    for liste in ("idees", "chiffres"):
        garde = []
        for it in f.get(liste) or []:
            if not isinstance(it, dict):
                continue
            if it.get("citation"):
                tot += 1
                ou = emplacement(texte, it["citation"])
                if ou and liste == "chiffres":  # the quote must contain the figure, otherwise it does not prove it
                    nums = re.findall(r"\d+(?:[.,]\d+)?", it.get("chiffre", ""))
                    if nums and not any(n in it["citation"] for n in nums):
                        ou = None
                if ou:
                    ok += 1
                    it["ou"] = ou
                else:
                    rejets.append(it.pop("citation"))
            garde.append(it)
        f[liste] = garde

    chemin = ecrire_md(uid, rel, meta, f, ok, tot)
    idx = lire_index()
    idx[uid] = {"source": rel, "fiche": chemin, "titre": meta.get("titre"), "auteur": meta.get("auteur"), "lien": meta.get("source"),
                "confiance": int(meta.get("confiance", "2") or 2), "themes": f["themes"], "niveau": f.get("niveau"),
                "mots_cles": f.get("mots_cles", []), "resume": f.get("resume", ""), "citations_ok": ok, "citations_total": tot}
    ecrire_index(idx)
    ecrire_a_refaire(lire_a_refaire() | set(f["themes"]))

    print(f"fiche: bibliotheque/{chemin} · quotes verified {ok}/{tot} · themes: {', '.join(f['themes']) or 'none'}")
    if inconnus:
        print(f"unknown themes ignored: {', '.join(inconnus)} (create them with: python3 outils/theme.py nouveau <cle> \"description\")")
    for r in rejets:
        print(f"quote not found, removed: « {r[:120]} »")
    if rejets:
        print("-> copy the exact passage from the text and rerun, or leave the idea without a quote.")


if __name__ == "__main__":
    main()
