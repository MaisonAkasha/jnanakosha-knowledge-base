"""Optional local meaning index: finds passages that say the same thing in other words. Free, no key, Python 3.10+.

  python3 outils/sens.py --installer     try to install it (private venv + pinned model); keyword search stays otherwise
  python3 outils/sens.py --etat          is it active?

How it works: the multilingual-e5-small embedding model (MIT license, ONNX, 8-bit quantized, 118 MB) runs on this
computer with onnxruntime, in a private virtual environment of its own. After the one-time download nothing goes
online. The model files are pinned by revision and SHA-256; onnxruntime, tokenizers and numpy are installed as
binary wheels in version ranges known to work. When no Python here has onnxruntime wheels (for example macOS Intel
with only Python 3.14), it says so and Jñānakośa keeps working with keyword search.

Vectors are cached per knowledge base in bibliotheque/index-sens/ (derived data, ignored by git, rebuilt as needed).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from commun import BIB, MOTEUR
from materiel import SYSTEME, telecharger

VENV = MOTEUR / "sens-venv"
ECHEC = MOTEUR / "sens-indisponible.json"
MODELE_DOSSIER = MOTEUR / "models" / "multilingual-e5-small"
CACHE = BIB / "index-sens"
WORKER = Path(__file__).resolve().parent / "sens_moteur.py"

HF = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78"
FICHIERS = {  # file: sha256 (Xenova's ONNX export of intfloat/multilingual-e5-small, MIT)
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}
DEPS = ["onnxruntime>=1.17,<2", "tokenizers>=0.19,<1", "numpy>=1.23,<3"]


def python_venv(venv):
    return venv / ("Scripts/python.exe" if SYSTEME == "Windows" else "bin/python")


def pret():
    return python_venv(VENV).exists() and all((MODELE_DOSSIER / f).exists() for f in FICHIERS)


def candidats():
    """Pythons to try for the private venv: this one first, then others found on the machine."""
    vus, out = set(), []
    noms = [[sys.executable]]
    if SYSTEME == "Windows":
        noms += [["py", f"-3.{m}"] for m in (13, 12, 11, 10)]
    else:
        noms += [[n] for n in ("python3.13", "python3.12", "python3.11", "python3.10", "python3", "/usr/bin/python3")]
    for cmd in noms:
        if not (Path(cmd[0]).exists() or shutil.which(cmd[0])):
            continue
        r = subprocess.run([*cmd, "-c", "import sys;print(sys.executable)"], capture_output=True, text=True)
        exe = r.stdout.strip()
        if r.returncode == 0 and exe and Path(exe).resolve() not in vus:
            vus.add(Path(exe).resolve())
            out.append(cmd)
    return out


def installer():
    if pret():
        print(f"meaning index ready: {VENV}")
        return True
    MOTEUR.mkdir(parents=True, exist_ok=True)
    raisons = []
    for cmd in candidats():
        print(f"trying {' '.join(cmd)} for the meaning index...", file=sys.stderr, flush=True)
        with tempfile.TemporaryDirectory(dir=MOTEUR, prefix="sens-venv-") as d:  # a failed attempt leaves nothing
            tmp = Path(d) / "venv"
            r = subprocess.run([*cmd, "-m", "venv", str(tmp)], capture_output=True, text=True)
            if r.returncode == 0:
                r = subprocess.run([str(python_venv(tmp)), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                                    "--only-binary", ":all:", *DEPS], capture_output=True, text=True)
            if r.returncode == 0:
                tmp.rename(VENV)  # a venv still works from its new folder when run as `python script`
                break
            derniere = (r.stderr or r.stdout).strip().splitlines()
            raisons.append(f"{' '.join(cmd)}: {derniere[-1] if derniere else 'failed'}")
    if not python_venv(VENV).exists():
        ECHEC.write_text(json.dumps({"quand": time.strftime("%Y-%m-%d"), "raisons": raisons}, indent=1), encoding="utf-8")
        print("Meaning index unavailable on this machine (no onnxruntime wheel for the Pythons found). "
              "Keyword search keeps working. Details: " + str(ECHEC))
        return False
    for f, h in FICHIERS.items():
        telecharger(f"{HF}/{f}", MODELE_DOSSIER / f, h)
    if ECHEC.exists():
        ECHEC.rename(ECHEC.with_suffix(".old.json"))
    print(f"meaning index ready: {VENV}")
    return True


def etat():
    """One line for etat.py."""
    if pret():
        n = 0
        ids = CACHE / "ids.json"
        if ids.exists():
            n = len(json.loads(ids.read_text(encoding="utf-8")))
        return f"keywords + meaning index (multilingual-e5-small, local; {n} passages indexed)"
    if ECHEC.exists():
        return "keywords only (meaning index unavailable on this machine: no onnxruntime wheel for its Python)"
    return "keywords only (meaning index not installed: python3 outils/sens.py --installer)"


def scores(question, passages):
    """{passage id: cosine similarity} for the given passages, indexing the new ones first. None if unavailable."""
    if not pret():
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        entree = Path(d) / "entree.json"
        entree.write_text(json.dumps({"question": question, "passages": passages, "modele": str(MODELE_DOSSIER),
                                      "cache": str(CACHE)}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([str(python_venv(VENV)), str(WORKER), str(entree)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(f"(meaning index failed, keywords only: {r.stderr.strip()[-300:]})", file=sys.stderr)
        return None
    return json.loads(r.stdout)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--installer", action="store_true")
    ap.add_argument("--etat", action="store_true")
    a = ap.parse_args()
    if a.installer:
        sys.exit(0 if installer() else 1)
    print(etat())
