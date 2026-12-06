"""Detect the machine (OS, CPU, GPU, memory) and download files safely. Standard library only, Python 3.10+.

  python3 outils/materiel.py      print what was detected and the transcription plan that follows
"""
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

SYSTEME = platform.system()  # "Darwin", "Linux" or "Windows"
ARCH = platform.machine().lower()  # "arm64", "aarch64", "x86_64", "amd64"...


def dire(msg):
    print(msg, file=sys.stderr, flush=True)


def _sortie(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def coeurs_physiques():
    """Physical cores (performance cores on Apple silicon). whisper.cpp runs faster on physical cores than on
    hyper-threads: measured on a 4-core Intel i5, 4 threads 18 s vs 8 threads 23 s for the same recording."""
    n = 0
    if SYSTEME == "Darwin":
        n = int(_sortie(["sysctl", "-n", "hw.perflevel0.physicalcpu"]) or _sortie(["sysctl", "-n", "hw.physicalcpu"]) or 0)
    elif SYSTEME == "Linux":
        try:
            paires, phys, coeur = set(), None, None
            for ligne in Path("/proc/cpuinfo").read_text().splitlines():
                if ligne.startswith("physical id"):
                    phys = ligne.split(":")[1].strip()
                elif ligne.startswith("core id"):
                    coeur = ligne.split(":")[1].strip()
                    paires.add((phys, coeur))
            n = len(paires)
        except OSError:
            n = 0
    elif SYSTEME == "Windows":
        s = _sortie(["powershell", "-NoProfile", "-Command",
                     "(Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfCores -Sum).Sum"], timeout=20)
        n = int(s) if s.isdigit() else 0
    logiques = os.cpu_count() or 4
    # Virtual machines sometimes report one core for several virtual CPUs: then every CPU counts.
    return n if n and n * 2 >= logiques else logiques


def memoire_go():
    try:
        if SYSTEME == "Darwin":
            return int(_sortie(["sysctl", "-n", "hw.memsize"]) or 0) / 2**30
        if SYSTEME == "Linux":
            m = re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text())
            return int(m.group(1)) / 2**20 if m else 0
        if SYSTEME == "Windows":
            import ctypes

            class Etat(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong), ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            e = Etat()
            e.dwLength = ctypes.sizeof(Etat)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
            return e.ullTotalPhys / 2**30
    except (OSError, ValueError, AttributeError):
        pass
    return 0


def gpu_nvidia():
    """Name of the NVIDIA GPU if its driver answers, else ''."""
    if not shutil.which("nvidia-smi"):
        return ""
    noms = _sortie(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"]).splitlines()
    return noms[0].strip() if noms else ""


def nvcc():
    for c in (shutil.which("nvcc"), "/usr/local/cuda/bin/nvcc", "/opt/cuda/bin/nvcc"):
        if c and Path(c).exists():
            return c
    return ""


def vulkan_sdk():
    """True when Vulkan can be compiled against: the glslc shader compiler and the Vulkan headers."""
    if not shutil.which("glslc"):
        return False
    entetes = [Path(os.environ.get("VULKAN_SDK", "/nonexistent")) / "include" / "vulkan" / "vulkan.h",
               Path("/usr/include/vulkan/vulkan.h"), Path("/usr/local/include/vulkan/vulkan.h")]
    return any(p.exists() for p in entetes)


def detecter():
    apple_silicon = SYSTEME == "Darwin" and ARCH in ("arm64", "aarch64")
    return {
        "systeme": SYSTEME, "arch": ARCH, "apple_silicon": apple_silicon,
        "coeurs": coeurs_physiques(), "coeurs_logiques": os.cpu_count() or 0, "memoire_go": round(memoire_go(), 1),
        "nvidia": gpu_nvidia() if SYSTEME in ("Linux", "Windows") else "",
        "nvcc": nvcc() if SYSTEME == "Linux" else "",
        "vulkan": vulkan_sdk() if SYSTEME == "Linux" else False,
        "compilateur": bool((shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")) and shutil.which("make")),
    }


# --- Downloads and archives ----------------------------------------------------------------------

def sha256(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def telecharger(url, dest, attendu):
    """Download (curl when present: it uses the OS certificate store; else urllib), then check the SHA-256.
    A file already there with the right checksum is reused."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and sha256(dest) == attendu:
        return dest
    partiel = dest.with_name(dest.name + ".part")
    dire(f"downloading {url}")
    curl = shutil.which("curl")
    if curl:
        subprocess.run([curl, "-fL", "--retry", "3", "--proto", "=https", "--progress-bar", "-o", str(partiel), url], check=True)
    else:
        with urllib.request.urlopen(url, timeout=60) as r, open(partiel, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
    obtenu = sha256(partiel)
    if obtenu != attendu:
        sys.exit(f"Checksum mismatch for {url}: expected {attendu}, got {obtenu}. Nothing was installed.")
    partiel.replace(dest)
    return dest


def extraire(archive, dest):
    """Extract a .tar.gz or .zip without letting any entry escape the destination folder."""
    dest = Path(dest).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    if str(archive).endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for nom in z.namelist():
                if not (dest / nom).resolve().is_relative_to(dest):
                    sys.exit(f"Unsafe path in archive: {nom}")
            z.extractall(dest)
        return
    with tarfile.open(archive) as t:
        if hasattr(tarfile, "data_filter"):
            t.extractall(dest, filter="data")  # no absolute paths, no links leaving the folder, no devices
            return
        for m in t.getmembers():  # older Python 3.10/3.11 patch releases without extraction filters
            cible = (dest / m.name).resolve()
            if not cible.is_relative_to(dest) or m.isdev() or (m.issym() and not (cible.parent / m.linkname).resolve().is_relative_to(dest)):
                sys.exit(f"Unsafe entry in archive: {m.name}")
        t.extractall(dest)


if __name__ == "__main__":
    hw = detecter()
    print(json.dumps(hw, indent=1, ensure_ascii=False))
    try:
        from transcrire import plan
        print(json.dumps(plan(hw), indent=1, ensure_ascii=False))
    except ImportError:
        pass
