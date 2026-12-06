"""Create a new Jñānakośa folder from the kit template. Works the same on macOS, Linux and Windows. Python 3.10+.

  python3 <kit>/template/outils/creer.py <folder>

Creates <folder>/sources, bibliotheque/{themes,fiches}, tmp, copies the tools and AGENTS.md, writes .gitignore,
copies jnanakosha.example.json to jnanakosha.json (for the agent to fill in) and records the folder in
~/.config/jnanakosha/path. Refuses a folder that already holds other files. Never deletes anything.
"""
import shutil
import sys
from pathlib import Path

MODELE = Path(__file__).resolve().parent.parent  # the kit's template/ folder


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    k = Path(sys.argv[1]).expanduser().resolve()
    if k.exists() and any(k.iterdir()) and not (k / "jnanakosha.json").exists():
        sys.exit(f"{k} already holds files: choose an empty or new folder.")
    for d in ("sources", "bibliotheque/themes", "bibliotheque/fiches", "tmp"):
        (k / d).mkdir(parents=True, exist_ok=True)
    shutil.copytree(MODELE / "outils", k / "outils", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "creer.py"))
    shutil.copy2(MODELE / "AGENTS.md", k / "AGENTS.md")
    if not (k / "jnanakosha.json").exists():
        shutil.copy2(MODELE / "jnanakosha.example.json", k / "jnanakosha.json")
    gi = k / ".gitignore"
    if not gi.exists():
        gi.write_text("tmp/\n__pycache__/\n.DS_Store\nbibliotheque/index-sens/\n", encoding="utf-8")
    conf = Path.home() / ".config" / "jnanakosha"
    conf.mkdir(parents=True, exist_ok=True)
    (conf / "path").write_text(str(k), encoding="utf-8")
    print(f"Jñānakośa folder ready: {k}\nnext: fill in {k / 'jnanakosha.json'}, then: python3 outils/theme.py catalogue")


if __name__ == "__main__":
    main()
