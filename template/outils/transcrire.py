"""Local, free transcription of audio and video with whisper.cpp. Nothing leaves the computer. Python 3.10+.

  python3 outils/transcrire.py --installer [--modele auto|base|small|medium|turbo|large-v3-turbo] [--reconstruire]
  python3 outils/transcrire.py --verifier          what is installed, and the plan for this machine
  python3 outils/transcrire.py <file> [--langue fr] [--modele ...]   print the transcript

The engine goes into ~/.local/share/jnanakosha-knowledge-base/ (or $JNANAKOSHA_HOME), per user, no admin rights.
What it uses, picked from the machine (see `python3 outils/materiel.py`):
  macOS Apple silicon   built from source with Metal (GPU)              default model: turbo
  macOS Intel           built from source, CPU + Accelerate             default model: base (small on 8+ cores)
  Linux + NVIDIA + CUDA built from source with CUDA                     default model: turbo
  Linux + Vulkan SDK    built from source with Vulkan                   default model: small
  Linux, CPU            built from source (official prebuilt binary when there is no compiler)
  Windows + NVIDIA      official prebuilt CUDA 12.4 binaries            default model: turbo
  Windows, CPU          official prebuilt OpenBLAS binaries (x64) or CPU binaries (ARM64)
"turbo" is large-v3-turbo quantized to 5 bits (574 MB). Source tarball, prebuilt binaries, cmake wheels and
models are all pinned by SHA-256.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from commun import MOTEUR
from materiel import SYSTEME, detecter, dire, extraire, telecharger

# --- Pinned versions and checksums (change them together) ----------------------------------------
WHISPER_TAG = "v1.9.6"
WHISPER_URL = f"https://github.com/ggml-org/whisper.cpp/archive/refs/tags/{WHISPER_TAG}.tar.gz"
WHISPER_SHA256 = "7ab15dc88022d2425ad94dcffd8abbf1b6d7018089b4e48d6b40780738e0b445"

# Official prebuilt binaries. The v1.9.6 release itself has none: they are published with build b5907, the commit
# just before the v1.9.6 tag (v1.9.6 only adds a build-script revert, ggml-org/whisper.cpp#4200).
# Digests from the GitHub release page.
PREBUILT_TAG = "b5907"
PREBUILT = {
    "win-cuda-x64": ("whisper-bin-win-cuda-12.4.0-x64.zip", "34f872ce724ca1ff0a4afca481853e5ee74250f8cb22153e499f953562846039"),
    "win-blas-x64": ("whisper-blas-bin-x64.zip", "98a4691eb23a3a2afe91b0773bea5b2b4bcd5e7432a49e588724e84268711f11"),
    "win-cpu-arm64": ("whisper-bin-win-cpu-arm64.zip", "4e522946827dcbc517d3cd7ee8d6cfe760e8143076924ac8513622694aa3ccfd"),
    "linux-cpu-x64": ("whisper-bin-ubuntu-x64.tar.gz", "a6199027fe5b4239c84171d2bca4c0ff44ec86a515494d5a39b237b212d429bd"),
    "linux-cpu-arm64": ("whisper-bin-ubuntu-arm64.tar.gz", "da2e86ac058e1db0281167355428665b82c0d92e4506d186a3894bec55ceefef"),
}

HF_REVISION = "5359861c739e955e79d9a303bcbc70fb988958b1"  # ggerganov/whisper.cpp on Hugging Face
MODELES = {
    # name: (file, size in bytes, sha256)
    "base": ("ggml-base.bin", 147951465, "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"),
    "small": ("ggml-small.bin", 487601967, "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b"),
    "medium": ("ggml-medium.bin", 1533763059, "6c14d5adee5f86394037b4e4e8b59f1673b6cee10e3cf0b11bbdbee79c156208"),
    "turbo": ("ggml-large-v3-turbo-q5_0.bin", 574041195, "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2"),
    "large-v3-turbo": ("ggml-large-v3-turbo.bin", 1624555275, "1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69"),
}

# cmake from its official PyPI wheels, only when cmake is missing (macOS, Linux x86_64/aarch64 glibc and musl).
CMAKE_REQ = ("cmake==4.5.1"
             " --hash=sha256:0186dbbe478778bf84be5285ae3ed7efdf16cd7956aa10b150b52d3d3846c853"   # macOS universal2
             " --hash=sha256:05f9049726eea26e73392069898c454035e0e27b81a0b17bbaab92250e38fe08"   # manylinux x86_64
             " --hash=sha256:6254189b778313382cc47450733602c4d9865e618a643a675277ac94f62fc300"   # manylinux aarch64
             " --hash=sha256:fd34cff601237196e9354adec94db05db73cecb4a0edd6d0574b58361e3b75c5"   # musllinux x86_64
             " --hash=sha256:01854c444de79634a0d7fc98d70fb6a06a9d42bee316efb09623fe35f2b9fa83\n")  # musllinux aarch64

VERSION = MOTEUR / "whisper-version.json"
EXE = ".exe" if SYSTEME == "Windows" else ""


def modele_cpu(hw):
    return "small" if hw["coeurs"] >= 8 else "base"


def plan(hw):
    """How to get whisper.cpp on this machine, and which model fits it."""
    if hw["systeme"] == "Darwin":
        if hw["apple_silicon"]:
            return {"methode": "build", "backend": "metal", "options": [], "modele": "turbo"}
        return {"methode": "build", "backend": "cpu", "options": ["-DGGML_METAL=OFF"], "modele": modele_cpu(hw)}
    if hw["systeme"] == "Windows":
        if hw["arch"] in ("arm64", "aarch64"):
            return {"methode": "prebuilt", "backend": "cpu", "paquet": "win-cpu-arm64", "modele": modele_cpu(hw)}
        if hw["nvidia"]:
            return {"methode": "prebuilt", "backend": "cuda", "paquet": "win-cuda-x64", "modele": "turbo"}
        return {"methode": "prebuilt", "backend": "cpu-openblas", "paquet": "win-blas-x64", "modele": modele_cpu(hw)}
    # Linux
    secours = "linux-cpu-arm64" if hw["arch"] in ("arm64", "aarch64") else "linux-cpu-x64"
    if not hw["compilateur"]:
        return {"methode": "prebuilt", "backend": "cpu", "paquet": secours, "modele": modele_cpu(hw)}
    if hw["nvidia"] and hw["nvcc"]:
        return {"methode": "build", "backend": "cuda", "options": ["-DGGML_CUDA=ON", f"-DCMAKE_CUDA_COMPILER={hw['nvcc']}"],
                "modele": "turbo", "secours": secours}
    if hw["vulkan"]:
        return {"methode": "build", "backend": "vulkan", "options": ["-DGGML_VULKAN=ON"], "modele": "small", "secours": secours}
    return {"methode": "build", "backend": "cpu", "options": [], "modele": modele_cpu(hw), "secours": secours}


def installe():
    if VERSION.exists():
        v = json.loads(VERSION.read_text(encoding="utf-8"))
        if v.get("tag") == WHISPER_TAG and v.get("binaire") and Path(v["binaire"]).is_file():
            return v
    return None


def trouver_cmake(tmp):
    """cmake from PATH, else a hash-pinned PyPI wheel in a throwaway venv (gone after the build)."""
    if shutil.which("cmake"):
        return shutil.which("cmake")
    dire("cmake not found: installing it from its official PyPI wheel into a temporary private venv (no admin rights)")
    venv = Path(tmp) / "cmake-venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    req = Path(tmp) / "cmake-requirements.txt"
    req.write_text(CMAKE_REQ, encoding="utf-8")
    subprocess.run([str(venv / "bin" / "python"), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                    "--only-binary", ":all:", "--require-hashes", "-r", str(req)], check=True)
    return str(venv / "bin" / "cmake")


def construire(options, backend):
    """Build whisper-cli from the pinned source. Source, build tree and cmake stay in a temporary folder."""
    if not (shutil.which("make") and (shutil.which("c++") or shutil.which("g++") or shutil.which("clang++"))):
        raise OSError("no C++ compiler or make (macOS: xcode-select --install; Debian/Ubuntu: the build-essential package)")
    archive = telecharger(WHISPER_URL, MOTEUR / "downloads" / f"whisper.cpp-{WHISPER_TAG}.tar.gz", WHISPER_SHA256)
    binaire = MOTEUR / "bin" / f"whisper-cli{EXE}"
    with tempfile.TemporaryDirectory(dir=MOTEUR, prefix="build-") as tmp:
        extraire(archive, tmp)
        src = Path(tmp) / f"whisper.cpp-{WHISPER_TAG.lstrip('v')}"
        cmake = trouver_cmake(tmp)
        build = src / "build"
        opts = ["-DCMAKE_BUILD_TYPE=Release", "-DBUILD_SHARED_LIBS=OFF", "-DWHISPER_BUILD_TESTS=OFF",
                "-DWHISPER_BUILD_SERVER=OFF", "-DWHISPER_SDL2=OFF", "-DGGML_CCACHE=OFF", *options]
        dire(f"building whisper.cpp {WHISPER_TAG} ({backend}), a few minutes, once")
        subprocess.run([cmake, "-S", str(src), "-B", str(build), *opts], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([cmake, "--build", str(build), "--config", "Release", "-j", str(os.cpu_count() or 4),
                        "--target", "whisper-cli"], check=True, stdout=subprocess.DEVNULL)
        binaire.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(build / "bin" / f"whisper-cli{EXE}", binaire)
    return binaire


def prebuilt(paquet):
    """Official prebuilt binaries, checked by SHA-256, unpacked in their own folder."""
    nom, attendu = PREBUILT[paquet]
    url = f"https://github.com/ggml-org/whisper.cpp/releases/download/{PREBUILT_TAG}/{nom}"
    archive = telecharger(url, MOTEUR / "downloads" / nom, attendu)
    dossier = MOTEUR / f"prebuilt-{PREBUILT_TAG}-{paquet}"
    if not dossier.exists():
        tmp = Path(tempfile.mkdtemp(dir=MOTEUR, prefix="unpack-"))
        extraire(archive, tmp)
        tmp.rename(dossier)  # appears only once complete
    trouves = sorted(dossier.rglob(f"whisper-cli{EXE}"))
    if not trouves:
        sys.exit(f"whisper-cli not found in {nom}")
    if SYSTEME != "Windows":
        trouves[0].chmod(0o755)
    return trouves[0]


def installer_moteur(reconstruire=False):
    v = installe()
    if v and not reconstruire:
        return v
    MOTEUR.mkdir(parents=True, exist_ok=True)
    hw = detecter()
    p = plan(hw)
    debut = time.time()
    backend, modele = p["backend"], p["modele"]
    if p["methode"] == "prebuilt":
        binaire = prebuilt(p["paquet"])
    else:
        try:
            binaire = construire(p["options"], backend)
        except (subprocess.CalledProcessError, OSError) as e:
            if backend in ("cuda", "vulkan"):  # GPU build failed: fall back to a CPU build
                dire(f"{backend} build failed ({e}); building for CPU instead")
                backend, modele = "cpu", modele_cpu(hw)
                try:
                    binaire = construire([], backend)
                except (subprocess.CalledProcessError, OSError):
                    binaire, backend = prebuilt(p["secours"]), "cpu (prebuilt)"
            elif p.get("secours"):
                dire(f"build failed ({e}); using the official prebuilt CPU binary instead")
                binaire, backend = prebuilt(p["secours"]), "cpu (prebuilt)"
            else:
                sys.exit(f"Could not build whisper.cpp: {e}")
    v = {"tag": WHISPER_TAG, "backend": backend, "methode": p["methode"], "binaire": str(binaire),
         "modele_conseille": modele, "threads": hw["coeurs"], "secondes": round(time.time() - debut)}
    VERSION.write_text(json.dumps(v, indent=1), encoding="utf-8")
    dire(f"whisper.cpp {WHISPER_TAG} ready ({backend}) in {v['secondes']} s: {binaire}")
    return v


def choisir_modele(demande):
    """'auto' (or nothing) picks the model recommended for this machine; any other name is used as is."""
    if demande and demande != "auto":
        if demande not in MODELES:
            sys.exit(f"Unknown model {demande}: choose auto, " + ", ".join(MODELES))
        return demande
    v = installe()
    return v["modele_conseille"] if v else plan(detecter())["modele"]


def installer_modele(nom):
    fichier, taille, attendu = MODELES[nom]
    dest = MOTEUR / "models" / fichier
    if dest.exists() and dest.stat().st_size == taille:
        return dest
    return telecharger(f"https://huggingface.co/ggerganov/whisper.cpp/resolve/{HF_REVISION}/{fichier}", dest, attendu)


# Formats whisper-cli decodes by itself (built-in miniaudio), resampling to 16 kHz mono.
DIRECT = {".wav", ".mp3", ".flac"}


def vers_audio(chemin, dossier):
    """A 16 kHz mono WAV made with free local tools, or the file itself when whisper-cli can read it directly."""
    wav = Path(dossier) / "audio.wav"
    essais = []
    if shutil.which("afconvert"):  # macOS: audio files and the sound track of mov/mp4/m4v
        essais.append([["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", chemin, str(wav)]])
    if shutil.which("avconvert") and shutil.which("afconvert"):
        m4a = str(Path(dossier) / "piste.m4a")
        essais.append([["avconvert", "-s", chemin, "-o", m4a, "-p", "PresetAppleM4A", "--replace"],
                       ["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", m4a, str(wav)]])
    if shutil.which("ffmpeg"):  # every OS, every format, when installed
        essais.append([["ffmpeg", "-y", "-loglevel", "error", "-i", chemin, "-vn", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(wav)]])
    for etapes in essais:
        if all(subprocess.run(e, capture_output=True).returncode == 0 for e in etapes) and wav.exists() and wav.stat().st_size > 1000:
            return wav
    if Path(chemin).suffix.lower() in DIRECT:
        return Path(chemin)
    sys.exit("This file could not be turned into audio with the free local tools found here. "
             "Without ffmpeg, these formats work: wav, mp3, flac (every OS); on macOS also m4a, aac, aiff, caf, mov, mp4, m4v. "
             "For other formats (webm, mkv, ogg, opus, avi, or any video on Windows/Linux): install ffmpeg, "
             "which is then used automatically, or convert the file to mp3 with a free app (VLC: Media > Convert).")


def hms(ms):
    s = int(ms // 1000)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def transcrire(chemin, langue="fr", modele="auto", bloc_secondes=120):
    """Return (text, meta). The text carries a <!-- time hh:mm:ss --> marker every ~2 minutes, to locate quotes."""
    if not Path(chemin).exists():
        sys.exit(f"File not found: {chemin}")
    v = installer_moteur()
    modele = choisir_modele(modele)
    m = installer_modele(modele)
    with tempfile.TemporaryDirectory() as d:
        audio = vers_audio(str(chemin), d)
        sortie = Path(d) / "transcript"
        debut = time.time()
        cmd = [v["binaire"], "-m", str(m), "-f", str(audio), "-l", langue or "auto", "-oj", "-of", str(sortie),
               "-t", str(v.get("threads") or os.cpu_count() or 4), "-np"]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 and not str(v.get("backend", "")).startswith("cpu"):
            # GPU engine but the GPU cannot be used here (busy, missing driver, virtual machine): same engine on the CPU.
            dire(f"the {v['backend']} GPU could not be used; transcribing on the CPU instead")
            r = subprocess.run([*cmd, "-ng"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            v = dict(v, backend=f"{v['backend']} built, ran on CPU")
        if r.returncode != 0:
            sys.exit(f"whisper.cpp failed: {r.stderr[-600:]}")
        duree_calcul = time.time() - debut
        data = json.loads(sortie.with_suffix(".json").read_bytes().decode("utf-8", "replace"))
    segs = data.get("transcription", [])
    blocs, courant, debut_bloc = [], [], None
    for s in segs:
        t = (s.get("text") or "").strip()
        if not t:
            continue
        if debut_bloc is None:
            debut_bloc = s.get("offsets", {}).get("from", 0)
        courant.append(t)
        if s.get("offsets", {}).get("to", 0) - debut_bloc >= bloc_secondes * 1000:
            blocs.append(f"<!-- time {hms(debut_bloc)} -->\n" + " ".join(courant))
            courant, debut_bloc = [], None
    if courant:
        blocs.append(f"<!-- time {hms(debut_bloc)} -->\n" + " ".join(courant))
    audio_ms = segs[-1]["offsets"]["to"] if segs else 0
    meta = {"transcription": f"whisper.cpp {WHISPER_TAG} ({v['backend']}), model {modele}, language {langue}",
            "duree": hms(audio_ms), "calcul_secondes": round(duree_calcul, 1)}
    return "\n\n".join(blocs), meta


def verifier():
    hw = detecter()
    p = plan(hw)
    print(f"machine       : {hw['systeme']} {hw['arch']}, {hw['coeurs']} physical cores, {hw['memoire_go']} GB"
          + (", Apple silicon" if hw["apple_silicon"] else "") + (f", NVIDIA {hw['nvidia']}" if hw["nvidia"] else "")
          + (", CUDA toolkit" if hw["nvcc"] else "") + (", Vulkan SDK" if hw["vulkan"] else ""))
    print(f"plan          : {p['methode']} ({p['backend']}), default model {p['modele']}")
    print(f"engine folder : {MOTEUR}")
    v = installe()
    print(f"whisper.cpp   : {json.dumps(v) if v else 'not installed yet (python3 outils/transcrire.py --installer)'}")
    for nom, (fichier, taille, _) in MODELES.items():
        f = MOTEUR / "models" / fichier
        print(f"model {nom:14}: {'installed' if f.exists() and f.stat().st_size == taille else 'not downloaded'} ({taille / 1e6:.0f} MB)")
    for o in ("afconvert", "avconvert", "ffmpeg"):
        print(f"{o:20}: {'yes' if shutil.which(o) else 'no'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fichier", nargs="?")
    ap.add_argument("--installer", action="store_true")
    ap.add_argument("--reconstruire", action="store_true", help="rebuild or re-download the engine (e.g. after adding a GPU)")
    ap.add_argument("--verifier", action="store_true")
    ap.add_argument("--modele", default="auto", choices=["auto", *MODELES])
    ap.add_argument("--langue", default="fr")
    a = ap.parse_args()
    if a.installer:
        installer_moteur(a.reconstruire)
        print(f"model ready: {installer_modele(choisir_modele(a.modele))}")
    elif a.verifier:
        verifier()
    elif a.fichier:
        texte, meta = transcrire(a.fichier, a.langue, a.modele)
        print(texte)
        dire(json.dumps(meta, ensure_ascii=False))
    else:
        ap.print_help()
