#!/bin/bash
# Makes the 4 Jñānakośa skills visible to Claude Code and Codex, as links to this folder (a `git pull` updates them).
# For macOS and Linux (Windows: installer.ps1). Never overwrites a skill that does not belong to this kit.
# Never deletes anything: with --force, a foreign skill of the same name is moved to the Bin (macOS `trash`,
# Linux `gio trash`), or else to ~/.config/jnanakosha/replaced/, only after you asked for it.
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/.agents/skills ~/.claude/skills ~/.config/jnanakosha
echo "$KIT" > ~/.config/jnanakosha/kit

to_bin() {  # move aside instead of deleting
  if command -v trash >/dev/null; then trash "$1"
  elif command -v gio >/dev/null && gio trash "$1" 2>/dev/null; then :
  else mkdir -p ~/.config/jnanakosha/replaced && mv "$1" ~/.config/jnanakosha/replaced/"$(basename "$1")-$(date +%s)"; fi
}

for s in jnanakosha jnanakosha-setup jnanakosha-add jnanakosha-voice; do
  for d in ~/.agents/skills ~/.claude/skills; do
    target="$d/$s"
    if [ "$target" -ef "$KIT" ]; then echo "Skipped $target: it is the kit folder itself."; continue; fi
    if [ -L "$target" ] && [ "$(readlink "$target")" = "$KIT/skills/$s" ]; then continue; fi  # already ours
    if [ -e "$target" ] || [ -L "$target" ]; then
      if [ "$1" != "--force" ]; then
        echo "Warning: $target already exists and does not belong to this kit: left untouched (rerun with --force to move it to the Bin and replace it)."
        continue
      fi
      to_bin "$target"
    fi
    ln -s "$KIT/skills/$s" "$target"
  done
done

echo "Jñānakośa installed. Restart Claude Code (or Codex) and type: /jnanakosha-setup"
