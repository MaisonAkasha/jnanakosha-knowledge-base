"""Add a source to Jñānakośa. The original text is kept as is, never rewritten.

  python3 outils/ajouter.py --pdf book.pdf   --titre "..." --auteur "..." [--confiance 1]
  python3 outils/ajouter.py --url https://... [--titre ...] [--auteur ...]
  python3 outils/ajouter.py --texte note.md  --titre "..." --auteur "Me" --dossier notes --confiance 1
  python3 outils/ajouter.py --media talk.m4a --titre "..." --auteur "..." [--langue fr] [--modele auto|base|small|medium|turbo|large-v3-turbo]
Options: --dossier (sub-folder of sources/), --date, --confiance 1|2|3 (default 2), --remplacer.
Writes sources/<dossier>/<title>.md, then shows the next step: outils/etat.py.

Everything runs on this computer. Audio and video are transcribed locally by whisper.cpp (outils/transcrire.py):
the recording never leaves the machine. PDFs are read with pdftotext if present, otherwise with the macOS
PDFKit reader built locally with clang on first use, otherwise with pypdf (installed on first use into a private,
hash-pinned venv: this is the path on Windows and on Linux without poppler).
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from commun import MOTEUR, SOURCES, config, ecrire_index, lire_index, slugify

AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"

# Tiny macOS PDF reader (Apple PDFKit): one page per form feed, like pdftotext. Built once with clang.
LECTEUR_PDF_SRC = r"""
#import <Foundation/Foundation.h>
#import <PDFKit/PDFKit.h>
int main(int argc, const char *argv[]) {
  @autoreleasepool {
    if (argc != 2) { fprintf(stderr, "usage: pdftexte file.pdf\n"); return 2; }
    PDFDocument *doc = [[PDFDocument alloc] initWithURL:[NSURL fileURLWithPath:@(argv[1])]];
    if (!doc) { fprintf(stderr, "cannot open PDF\n"); return 1; }
    if (doc.isLocked) { fprintf(stderr, "PDF is password protected\n"); return 1; }
    for (NSInteger i = 0; i < doc.pageCount; i++) {
      NSString *t = [[doc pageAtIndex:i] string] ?: @"";
      fputs(t.UTF8String, stdout);
      fputs("\f", stdout);
    }
  }
  return 0;
}
"""


def lecteur_pdfkit():
    """Path to the local PDFKit reader, building it with clang if needed (macOS only)."""
    binaire = MOTEUR / "bin" / "pdftexte"
    if binaire.exists():
        return str(binaire)
    if sys.platform != "darwin" or not shutil.which("clang"):
        return None
    binaire.parent.mkdir(parents=True, exist_ok=True)
    src = MOTEUR / "pdftexte.m"
    src.write_text(LECTEUR_PDF_SRC)
    r = subprocess.run(["clang", "-fobjc-arc", "-O2", "-framework", "Foundation", "-framework", "PDFKit",
                        str(src), "-o", str(binaire)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return str(binaire) if r.returncode == 0 else None


# pypdf, pure Python, pinned by hash (typing_extensions is only needed on Python 3.10).
PYPDF_REQ = ("pypdf==7.2.0 --hash=sha256:5edb9b033dd55cecead9303370e6854c1a3b979669bde1c46024cde0228405b1\n"
             "typing_extensions==4.16.0 ; python_version < \"3.11\" "
             "--hash=sha256:481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8\n")
LIRE_PYPDF = "import json,sys\nfrom pypdf import PdfReader\nprint(json.dumps([(p.extract_text() or '') for p in PdfReader(sys.argv[1]).pages]))"


def pages_pypdf(chemin):
    """Pages of a PDF with pypdf: the installed one if any, else a private venv made once (no admin rights)."""
    try:
        from pypdf import PdfReader
        return [(p.extract_text() or "") for p in PdfReader(chemin).pages]
    except ImportError:
        pass
    venv = MOTEUR / "pdf-venv"
    py = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not py.exists():
        print("installing pypdf 7.2.0 into a private venv (once)", file=sys.stderr)
        MOTEUR.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(dir=MOTEUR, prefix="pdf-venv-"))
        subprocess.run([sys.executable, "-m", "venv", str(tmp)], check=True)
        req = tmp / "requirements.txt"
        req.write_text(PYPDF_REQ, encoding="utf-8")
        tpy = tmp / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        r = subprocess.run([str(tpy), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                            "--only-binary", ":all:", "--require-hashes", "-r", str(req)])
        if r.returncode != 0:
            sys.exit("Cannot read this PDF: no pdftotext, no PDFKit reader, and pypdf could not be installed (no internet?).")
        tmp.rename(venv)
    r = subprocess.run([str(py), "-c", LIRE_PYPDF, chemin], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"pypdf could not read this PDF: {r.stderr[-300:]}")
    return json.loads(r.stdout)


def depuis_pdf(chemin):
    pages = None
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-enc", "UTF-8", chemin, "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            pages = r.stdout.split("\f")
    if pages is None and (lecteur := lecteur_pdfkit()):
        r = subprocess.run([lecteur, chemin], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            pages = r.stdout.split("\f")
            if pages and not pages[-1].strip():
                pages = pages[:-1]
    if pages is None:
        pages = pages_pypdf(chemin)
    out = []
    for i, t in enumerate(pages, 1):
        t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)  # rejoin words cut at line end (récupé-\nration)
        lignes = [re.sub(r"[ \t]+", " ", x).strip() for x in t.split("\n")]
        lignes = [l for l in lignes if l and not re.fullmatch(r"\d{1,4}", l)]  # drop lone page numbers
        if len(" ".join(lignes).split()) >= 5:
            out.append(f"<!-- page {i} -->\n" + "\n".join(lignes))
    texte = "\n\n".join(out)
    if len(texte.split()) < 50:
        sys.exit("This PDF has almost no text: it is probably a scan. It needs text recognition (OCR) first.")
    return texte, {"pages": len(pages)}


class Lecteur(HTMLParser):
    """Keeps the readable text of a web page (headings, paragraphs, lists), without menus or scripts."""
    GARDE = {"p", "h1", "h2", "h3", "h4", "li", "blockquote", "td", "pre"}
    SAUTE = {"script", "style", "nav", "header", "footer", "aside", "form", "noscript", "svg"}

    def __init__(self):
        super().__init__()
        self.blocs, self.buf, self.pile, self.saute, self.titre, self.auteur, self.dans_titre = [], [], [], 0, "", "", False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SAUTE:
            self.saute += 1
        if tag == "title":
            self.dans_titre = True
        if tag == "meta" and (a.get("name") == "author" or a.get("property") == "article:author") and a.get("content"):
            self.auteur = self.auteur or a["content"]
        if tag in self.GARDE:
            self.vider()
            self.pile.append(tag)

    def handle_endtag(self, tag):
        if tag in self.SAUTE and self.saute:
            self.saute -= 1
        if tag == "title":
            self.dans_titre = False
        if tag in self.GARDE:
            self.vider(tag)

    def handle_data(self, d):
        if self.dans_titre:
            self.titre += d
        elif not self.saute and self.pile:
            self.buf.append(d)

    def vider(self, tag=None):
        t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if t:
            tag = tag or (self.pile[-1] if self.pile else "p")
            self.blocs.append(("## " if tag in ("h1", "h2") else "### " if tag in ("h3", "h4") else "- " if tag == "li" else "") + t)
        self.buf = []
        if tag and self.pile:
            self.pile.pop()


def lire_page(url):
    """Fetch a page. curl first (macOS certificate store), urllib as a fallback."""
    if not url.startswith(("https://", "http://")):
        sys.exit("Only http(s) links can be added.")
    if shutil.which("curl"):
        r = subprocess.run(["curl", "-fsSL", "--max-time", "30", "--proto", "=https,http", "-A", AGENT, url], capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace")
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def depuis_url(url):
    html = lire_page(url)
    try:  # better extraction if trafilatura happens to be installed
        import trafilatura
        j = trafilatura.bare_extraction(html, url=url, with_metadata=True, include_tables=True)
        j = (j.as_dict() if hasattr(j, "as_dict") else j) or {}
        if len((j.get("text") or "").split()) >= 50:
            return j["text"].strip(), {"titre": j.get("title"), "auteur": j.get("author"), "date": j.get("date"), "source": url}
    except ImportError:
        pass
    p = Lecteur()
    p.feed(html)
    p.vider()
    return "\n\n".join(p.blocs), {"titre": p.titre.strip(), "auteur": p.auteur, "source": url}


def depuis_media(chemin, langue, modele):
    from transcrire import transcrire
    texte, meta = transcrire(chemin, langue, modele)
    print(f"transcribed locally: {meta['transcription']}, audio {meta['duree']}, computed in {meta['calcul_secondes']} s")
    return texte, meta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--pdf")
    g.add_argument("--url")
    g.add_argument("--media")
    g.add_argument("--texte")
    ap.add_argument("--titre")
    ap.add_argument("--auteur")
    ap.add_argument("--dossier")
    ap.add_argument("--date", default="")
    ap.add_argument("--confiance", type=int, default=2, choices=[1, 2, 3])
    ap.add_argument("--remplacer", action="store_true")
    ap.add_argument("--langue", help="language spoken in the recording (default: 'langue' of jnanakosha.json, else fr; 'auto' to detect)")
    ap.add_argument("--modele", choices=["auto", "base", "small", "medium", "turbo", "large-v3-turbo"],
                    help="whisper model (default: 'modele_transcription' of jnanakosha.json, else auto = best for this machine)")
    a = ap.parse_args()

    if a.pdf:
        texte, meta = depuis_pdf(a.pdf)
        dossier = a.dossier or f"livres/{slugify(a.auteur or 'divers')}"
    elif a.url:
        texte, meta = depuis_url(a.url)
        dossier = a.dossier or "web"
    elif a.media:
        try:
            c = config()
        except (OSError, ValueError):
            c = {}
        texte, meta = depuis_media(a.media, a.langue or c.get("langue") or "fr", a.modele or c.get("modele_transcription") or "auto")
        dossier = a.dossier or "videos"
    else:
        texte, meta = Path(a.texte).read_text(encoding="utf-8").strip(), {}
        dossier = a.dossier or "notes"

    titre = (a.titre or meta.get("titre") or Path(a.pdf or a.media or a.texte or "sans-titre").stem).replace('"', "'").strip()
    auteur = a.auteur or meta.get("auteur") or "Inconnu"
    if len(texte.split()) < 30:
        sys.exit("Source almost empty: nothing was added.")
    f = SOURCES / dossier / f"{slugify(titre)}.md"
    if f.exists() and not a.remplacer:
        sys.exit(f"Already exists: {f.relative_to(SOURCES.parent)} (add --remplacer to redo it)")
    f.parent.mkdir(parents=True, exist_ok=True)
    origine = meta.get("source") or Path(a.pdf or a.media or a.texte).name
    f.write_text(
        f'---\ntitre: "{titre}"\nauteur: {auteur}\nsource: "{origine}"\ndossier: "{dossier}"\n'
        f'date: {a.date or meta.get("date") or ""}\najoute: {date.today()}\nconfiance: {a.confiance}\n'
        + (f'pages: {meta["pages"]}\n' if meta.get("pages") else "")
        + (f'transcription: "{meta["transcription"]}"\nduree: "{meta["duree"]}"\n' if meta.get("transcription") else "")
        + f"---\n\n# {titre}\n\n{texte}\n", encoding="utf-8")
    rel = f.relative_to(SOURCES).as_posix()
    if a.remplacer:  # the old fiches of this source will be redone
        idx = lire_index()
        ecrire_index({k: v for k, v in idx.items() if v["source"] != rel})
    print(f"added: sources/{rel} ({len(texte.split())} words, confiance {a.confiance})")
    print("next: python3 outils/etat.py")


if __name__ == "__main__":
    main()
