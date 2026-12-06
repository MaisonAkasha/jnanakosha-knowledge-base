"""End-to-end test of a fresh Jñānakośa, used by .github/workflows/test.yml on macOS, Linux and Windows.

  python tests/ci_test.py <empty work folder>

Creates a knowledge base with creer.py, adds a text, a PDF and a 14 s French recording (model `base`, to keep it
short), then checks: the transcript holds the expected words, the PDF can be read through pypdf, keyword search
finds the right passage, the meaning index installs and answers (or reports cleanly that it is unavailable), and
etat.py prints the search mode. Uses only the committed fixtures in tests/fixtures/.
"""
import json
import os
import subprocess
import sys
import unicodedata
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FIX = KIT / "tests" / "fixtures"
PY = sys.executable
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def plat(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def lancer(*args, cwd, attendu=0):
    print(f"\n$ {' '.join(str(a) for a in args)}", flush=True)
    r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=ENV)
    print(r.stdout[-4000:], flush=True)
    if r.stderr.strip():
        print("[stderr]", r.stderr[-4000:], flush=True)
    if attendu is not None and r.returncode != attendu:
        sys.exit(f"FAILED (exit {r.returncode}): {' '.join(str(a) for a in args)}")
    return r


def verifie(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        sys.exit(f"FAILED: {msg}")


def main():
    k = Path(sys.argv[1]).resolve()
    lancer(PY, KIT / "template" / "outils" / "creer.py", k, cwd=KIT)
    conf = json.loads((k / "jnanakosha.json").read_text(encoding="utf-8"))
    conf.update({"nom": "CI", "domaine": "respiration et yoga", "themes": {"respiration": "le souffle", "postures": "les postures"}})
    (k / "jnanakosha.json").write_text(json.dumps(conf, ensure_ascii=False, indent=2), encoding="utf-8")
    o = k / "outils"

    lancer(PY, o / "materiel.py", cwd=k)
    lancer(PY, o / "ajouter.py", "--texte", FIX / "note.md", "--titre", "Notes postures", "--auteur", "CI",
           "--dossier", "notes", "--confiance", "1", cwd=k)
    lancer(PY, o / "ajouter.py", "--pdf", FIX / "livre.pdf", "--titre", "Livre du souffle", "--auteur", "CI", cwd=k)
    livre = (k / "sources" / "livres" / "ci" / "livre-du-souffle.md").read_text(encoding="utf-8")
    verifie("<!-- page 2 -->" in livre and "retention" in plat(livre), "PDF added with its pages")

    # pypdf path (the one Windows and Linux without poppler use), called directly.
    r = lancer(PY, "-c", f"import sys; sys.path.insert(0, r'{o}'); import ajouter, json; "
               f"print(json.dumps(ajouter.pages_pypdf(r'{FIX / 'livre.pdf'}')))", cwd=k)
    pages = json.loads(r.stdout.strip().splitlines()[-1])
    verifie(len(pages) == 2 and "debutant" in plat(pages[1]), "pypdf reads both pages")

    # Transcription: engine for this OS (prebuilt on Windows, built elsewhere), model base.
    lancer(PY, o / "transcrire.py", "--verifier", cwd=k)
    lancer(PY, o / "ajouter.py", "--media", FIX / "voix.wav", "--titre", "Seance respiration", "--auteur", "CI",
           "--confiance", "1", "--modele", "base", cwd=k)
    voix = plat((k / "sources" / "videos" / "seance-respiration.md").read_text(encoding="utf-8"))
    print(voix)
    for mot in ("respiration", "coherence cardiaque", "cinq secondes|5 secondes", "inspire"):
        verifie(any(m in voix for m in mot.split("|")), f"transcript holds « {mot} »")
    verifie("<!-- time 00:00:00 -->" in voix, "transcript carries a time marker")
    lancer(PY, o / "transcrire.py", "--verifier", cwd=k)

    # GPU engines: prove the CPU fallback. The first whisper-cli call is made to fail as if the GPU were unusable;
    # transcrire.py must retry with -ng (CPU) and still return the text.
    r = lancer(PY, "-c", f"""
import sys, json, subprocess; sys.path.insert(0, r'{o}')
import transcrire
v = transcrire.installe()
print('backend', v['backend'])
vrai = subprocess.run
appels = []
def faux(cmd, *a, **kw):
    if cmd and cmd[0] == v['binaire']:
        appels.append(list(cmd))
        if '-ng' not in cmd:
            return subprocess.CompletedProcess(cmd, 1, '', 'simulated: GPU not usable')
    return vrai(cmd, *a, **kw)
v_force = dict(v, backend='metal' if v['backend'].startswith('cpu') else v['backend'])
transcrire.installer_moteur = lambda *a, **k: v_force
transcrire.subprocess.run = faux
texte, meta = transcrire.transcrire(r'{FIX / 'voix.wav'}', 'fr', 'base')
print(json.dumps({{'meta': meta, 'appels': len(appels), 'ng': '-ng' in appels[-1], 'texte': texte[:120]}}, ensure_ascii=False))
""", cwd=k)
    res = json.loads(r.stdout.strip().splitlines()[-1])
    verifie(res["appels"] == 2 and res["ng"] and "ran on CPU" in res["meta"]["transcription"]
            and "respiration" in plat(res["texte"]), "GPU failure falls back to the CPU (-ng) and still transcribes")

    # Keyword search finds the right passage.
    r = lancer(PY, o / "chercher.py", "rétention débutant secondes", "--mots", "-n", "1", cwd=k)
    verifie("livre-du-souffle.md (page 2" in r.stdout, "keyword search: page 2 of the PDF first")
    r = lancer(PY, o / "chercher.py", "coherence cardiaque", "--mots", "-n", "1", cwd=k)
    verifie("seance-respiration.md (time 00:00:00" in r.stdout, "keyword search finds the transcript")

    # Meaning index: installs and answers, or says cleanly that it is unavailable.
    r = lancer(PY, o / "sens.py", "--installer", cwd=k, attendu=None)
    if r.returncode == 0:
        lancer(PY, o / "chercher.py", "--indexer", cwd=k)
        r2 = lancer(PY, o / "chercher.py", "Is it safe to hold my breath when pregnant?", "--sens", "-n", "1", cwd=k)
        verifie("(search: meaning index only)" in r2.stdout and "sources/" in r2.stdout, "meaning index answers an English question")
        r3 = lancer(PY, o / "chercher.py", "combien de minutes par jour", "-n", "2", cwd=k)
        verifie("(search: keywords + meaning index)" in r3.stdout, "default search combines keywords and meaning")
        attendu_mode = "keywords + meaning index"
    else:
        verifie("unavailable" in r.stdout, "meaning index reports cleanly that it is unavailable")
        attendu_mode = "keywords only"
    r = lancer(PY, o / "etat.py", cwd=k)
    verifie(f"Search mode: {attendu_mode}" in r.stdout, f"etat.py prints the mode ({attendu_mode})")
    verifie("Transcription: whisper.cpp v1.9.6" in r.stdout, "etat.py prints the transcription engine")
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
