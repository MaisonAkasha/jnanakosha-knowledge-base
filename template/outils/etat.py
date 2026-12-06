"""Where Jñānakośa stands, and reading one unit to summarise.

  python3 outils/etat.py            what is left to do (units without a fiche, themes to redo)
  python3 outils/etat.py lire UID   print the text of a unit (a source, or a part of a long source)
"""
import sys

import sens
from commun import config, lire_a_refaire, lire_index, unites
from transcrire import installe


def etat():
    c = config()
    idx = lire_index()
    tout = unites()
    reste = [u for u in tout if u[0] not in idx]
    print(f"Jñānakośa « {c.get('nom', '')} »: {len({u[1] for u in tout})} sources, {len(idx)} fiches, {len(c.get('themes', {}))} themes.")
    if reste:
        print(f"\n{len(reste)} unit(s) to summarise (UID · words · confiance):")
        for uid, _, meta, corps in reste:
            print(f"  {uid} · {len(corps.split())} words · confiance {meta.get('confiance', '2')}")
    else:
        print("\nEvery source has its fiche.")
    a = lire_a_refaire()
    print(f"\nThemes to redo: {', '.join(sorted(a)) if a else 'none'}")
    print(f"\nSearch mode: {sens.etat()}")
    v = installe()
    print("Transcription: " + (f"whisper.cpp {v['tag']} ({v['backend']}), default model {v['modele_conseille']}" if v
                               else "engine not installed yet (built on the first recording, or: python3 outils/transcrire.py --installer)"))


def lire(uid):
    for u, rel, meta, corps in unites():
        if u == uid:
            print(f"UID: {u}\nTITRE: {meta.get('titre')}\nAUTEUR: {meta.get('auteur')}\nCONFIANCE: {meta.get('confiance')}\n"
                  f"SOURCE: sources/{rel}\nWORDS: {len(corps.split())}\n\n{corps}")
            return
    sys.exit(f"Unknown UID: {uid} (see python3 outils/etat.py)")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "lire":
        lire(sys.argv[2])
    else:
        etat()
