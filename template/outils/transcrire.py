"""Local, free transcription of audio and video with whisper.cpp. Nothing leaves the computer.

  python3 outils/transcrire.py --installer [--modele base|small]   build the engine and download the model (once)
  python3 outils/transcrire.py --verifier                          show what is installed
  python3 outils/transcrire.py <file> [--langue fr] [--modele base|small]   print the transcript

On first use it builds whisper.cpp from a pinned, checksum-verified release into
~/.local/share/jnanakosha-knowledge-base/ (or $JNANAKOSHA_HOME). No admin password, nothing system-wide.
Needs: Xcode command line tools (clang, make), curl, an internet connection the first time only.
cmake is taken from PATH, or installed from its official PyPI wheel into a private venv (hash-pinned).
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

from commun import MOTEUR

# --- Pinned versions and checksums (change all of them together) ---------------------------------
WHISPER_TAG = "v1.9.6"
WHISPER_URL = f"https://github.com/ggml-org/whisper.cpp/archive/refs/tags/{WHISPER_TAG}.tar.gz"
WHISPER_SHA256 = "7ab15dc88022d2425ad94dcffd8abbf1b6d7018089b4e48d6b40780738e0b445"

HF_REVISION = "5359861c739e955e79d9a303bcbc70fb988958b1"  # ggerganov/whisper.cpp on Hugging Face
MODELES = {
    # name: (file, size in bytes, sha256)
    "base": ("ggml-base.bin", 147951465, "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"),
    "small": ("ggml-small.bin", 487601967, "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b"),
}

CMAKE_REQ = ("cmake==4.5.1 "
             "--hash=sha256:0186dbbe478778bf84be5285ae3ed7efdf16cd7956aa10b150b52d3d3846c853\n")  # macOS universal2 wheel

BIN = MOTEUR / "bin" / "whisper-cli"
VERSION = MOTEUR / "whisper-version.json"


def dire(msg):
    print(msg, file=sys.stderr, flush=True)


def sha256(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def telecharger(url, dest, attendu):
    """Download with curl (uses the macOS certificate store), then check the SHA-256. Reuses a verified file."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and sha256(dest) == attendu:
        return
    partiel = dest.with_name(dest.name + ".part")
    dire(f"downloading {url}")
    subprocess.run(["curl", "-fL", "--retry", "3", "--proto", "=https", "--progress-bar", "-o", str(partiel), url], check=True)
    obtenu = sha256(partiel)
    if obtenu != attendu:
        sys.exit(f"Checksum mismatch for {url}: expected {attendu}, got {obtenu}. Nothing was installed.")
    partiel.replace(dest)


def trouver_cmake(tmp):
    """cmake from PATH, else a hash-pinned PyPI wheel in a throwaway venv (gone after the build)."""
    if shutil.which("cmake"):
        return shutil.which("cmake")
    dire("cmake not found: installing it from its official PyPI wheel into a temporary private venv (no admin password)")
    venv = Path(tmp) / "cmake-venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    req = Path(tmp) / "cmake-requirements.txt"
    req.write_text(CMAKE_REQ)
    subprocess.run([str(venv / "bin" / "python"), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                    "--only-binary", ":all:", "--require-hashes", "-r", str(req)], check=True)
    return str(venv / "bin" / "cmake")


def verifier_outils():
    manque = [o for o in ("curl", "make", "cc") if not shutil.which(o)]
    if manque:
        sys.exit("Missing build tools: " + ", ".join(manque) +
                 ". On a Mac, install the Xcode command line tools with: xcode-select --install")


def installer_moteur():
    if BIN.exists() and VERSION.exists() and json.loads(VERSION.read_text()).get("tag") == WHISPER_TAG:
        return
    verifier_outils()
    debut = time.time()
    archive = MOTEUR / "downloads" / f"whisper.cpp-{WHISPER_TAG}.tar.gz"
    telecharger(WHISPER_URL, archive, WHISPER_SHA256)
    MOTEUR.mkdir(parents=True, exist_ok=True)
    # Source, build tree and cmake live in a temporary folder: only the finished binary is kept.
    with tempfile.TemporaryDirectory(dir=MOTEUR, prefix="build-") as tmp:
        with tarfile.open(archive) as t:
            t.extractall(tmp, filter="data")  # "data" filter: no absolute paths, links or devices
        src = Path(tmp) / f"whisper.cpp-{WHISPER_TAG.lstrip('v')}"
        cmake = trouver_cmake(tmp)
        build = src / "build"
        options = ["-DCMAKE_BUILD_TYPE=Release", "-DBUILD_SHARED_LIBS=OFF", "-DWHISPER_BUILD_TESTS=OFF",
                   "-DWHISPER_BUILD_SERVER=OFF", "-DWHISPER_SDL2=OFF", "-DGGML_CCACHE=OFF"]
        if platform.system() == "Darwin" and platform.machine() == "x86_64":
            options.append("-DGGML_METAL=OFF")  # Intel Macs: CPU + Accelerate is the reliable path
        dire("building whisper.cpp (a few minutes, once)")
        subprocess.run([cmake, "-S", str(src), "-B", str(build), *options], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([cmake, "--build", str(build), "--config", "Release", "-j", str(os.cpu_count() or 4),
                        "--target", "whisper-cli"], check=True, stdout=subprocess.DEVNULL)
        BIN.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(build / "bin" / "whisper-cli", BIN)
    VERSION.write_text(json.dumps({"tag": WHISPER_TAG, "sha256": WHISPER_SHA256,
                                   "build_seconds": round(time.time() - debut)}, indent=1))
    dire(f"whisper.cpp {WHISPER_TAG} ready in {round(time.time() - debut)} s: {BIN}")


def installer_modele(nom):
    if nom not in MODELES:
        sys.exit(f"Unknown model {nom}: choose " + " or ".join(MODELES))
    fichier, _, attendu = MODELES[nom]
    dest = MOTEUR / "models" / fichier
    if dest.exists() and dest.stat().st_size == MODELES[nom][1]:
        return dest
    telecharger(f"https://huggingface.co/ggerganov/whisper.cpp/resolve/{HF_REVISION}/{fichier}", dest, attendu)
    return dest


def vers_wav(chemin, dossier):
    """Convert any audio or video to 16 kHz mono WAV with free tools: afconvert, then avconvert (macOS), then ffmpeg if present."""
    wav = Path(dossier) / "audio.wav"
    essais = []
    if shutil.which("afconvert"):
        essais.append([["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", chemin, str(wav)]])
    if shutil.which("avconvert") and shutil.which("afconvert"):
        m4a = str(Path(dossier) / "piste.m4a")  # extracts the sound track of a video (mov, mp4, m4v)
        essais.append([["avconvert", "-s", chemin, "-o", m4a, "-p", "PresetAppleM4A", "--replace"],
                       ["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", m4a, str(wav)]])
    if shutil.which("ffmpeg"):
        essais.append([["ffmpeg", "-y", "-loglevel", "error", "-i", chemin, "-vn", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(wav)]])
    for etapes in essais:
        if all(subprocess.run(e, capture_output=True).returncode == 0 for e in etapes) and wav.exists() and wav.stat().st_size > 1000:
            return wav
    sys.exit("This file could not be converted to audio with the free macOS tools (afconvert, avconvert). "
             "Formats that work: mp3, m4a, aac, wav, aiff, caf, flac, mov, mp4, m4v. "
             "For webm, mkv, ogg, opus or avi: install ffmpeg (used automatically when present), "
             "or convert the file to mp4 or m4a with a free app (VLC: Media > Convert).")


def hms(ms):
    s = int(ms // 1000)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def transcrire(chemin, langue="fr", modele="base", bloc_secondes=120):
    """Return (text, meta). The text carries a <!-- time hh:mm:ss --> marker every ~2 minutes, to locate quotes."""
    if not Path(chemin).exists():
        sys.exit(f"File not found: {chemin}")
    installer_moteur()
    m = installer_modele(modele)
    with tempfile.TemporaryDirectory() as d:
        wav = vers_wav(str(chemin), d)
        sortie = Path(d) / "transcript"
        debut = time.time()
        r = subprocess.run([str(BIN), "-m", str(m), "-f", str(wav), "-l", langue or "auto", "-oj", "-of", str(sortie),
                            "-t", str(min(8, os.cpu_count() or 4)), "-np"], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"whisper.cpp failed: {r.stderr[-600:]}")
        duree_calcul = time.time() - debut
        data = json.loads((sortie.with_suffix(".json")).read_bytes().decode("utf-8", "replace"))
    segs = data.get("transcription", [])
    blocs, courant, debut_bloc = [], [], None
    for s in segs:
        t = (s.get("text") or "").strip()
        if not t:
            continue
        de = s.get("offsets", {}).get("from", 0)
        if debut_bloc is None:
            debut_bloc = de
        courant.append(t)
        if s.get("offsets", {}).get("to", 0) - debut_bloc >= bloc_secondes * 1000:
            blocs.append(f"<!-- time {hms(debut_bloc)} -->\n" + " ".join(courant))
            courant, debut_bloc = [], None
    if courant:
        blocs.append(f"<!-- time {hms(debut_bloc)} -->\n" + " ".join(courant))
    audio_ms = segs[-1]["offsets"]["to"] if segs else 0
    meta = {"transcription": f"whisper.cpp {WHISPER_TAG}, model {modele}, language {langue}",
            "duree": hms(audio_ms), "calcul_secondes": round(duree_calcul, 1)}
    return "\n\n".join(blocs), meta


def verifier():
    print(f"engine folder : {MOTEUR}")
    if VERSION.exists():
        print(f"whisper.cpp   : {json.loads(VERSION.read_text())} -> {BIN}")
    else:
        print("whisper.cpp   : not built yet (python3 outils/transcrire.py --installer)")
    for nom, (fichier, taille, _) in MODELES.items():
        p = MOTEUR / "models" / fichier
        print(f"model {nom:5} : {'installed' if p.exists() and p.stat().st_size == taille else 'not downloaded'} ({taille / 1e6:.0f} MB)")
    for o in ("afconvert", "avconvert", "ffmpeg"):
        print(f"{o:13} : {'yes' if shutil.which(o) else 'no'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fichier", nargs="?")
    ap.add_argument("--installer", action="store_true")
    ap.add_argument("--verifier", action="store_true")
    ap.add_argument("--modele", default="base", choices=list(MODELES))
    ap.add_argument("--langue", default="fr")
    a = ap.parse_args()
    if a.installer:
        installer_moteur()
        print(f"model ready: {installer_modele(a.modele)}")
    elif a.verifier:
        verifier()
    elif a.fichier:
        texte, meta = transcrire(a.fichier, a.langue, a.modele)
        print(texte)
        dire(json.dumps(meta, ensure_ascii=False))
    else:
        ap.print_help()
