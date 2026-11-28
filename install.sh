#!/usr/bin/env bash
# Codelander installer. Run from a clone of the repo.
#
#   ./install.sh claude            Claude Code plugin (rules, memory, guard, proof gate)
#   ./install.sh skill             Claude Code skill only, no hooks
#   ./install.sh codex [DIR]       append rules to DIR/AGENTS.md (default ~/.codex)
#   ./install.sh agents [DIR]      append the rules to DIR/AGENTS.md (default: current dir)
#   ./install.sh cursor [DIR]      add a Cursor rule to DIR/.cursor/rules (default: current dir)
#   ./install.sh opencode [DIR]    OpenCode plugin into DIR/plugins (default ~/.config/opencode)
#   ./install.sh cli               put the `codelander` command in ~/.local/bin
#   ./install.sh all               claude + cli
#   ./install.sh <target> --uninstall
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:-}"
DIR_ARG="${2:-}"
UNINSTALL=0
for a in "$@"; do [[ "$a" == "--uninstall" ]] && UNINSTALL=1; done
[[ "$DIR_ARG" == "--uninstall" ]] && DIR_ARG=""

START="<!-- codelander:start -->"
END="<!-- codelander:end -->"

say() { printf '%s\n' "$*"; }
die() { printf 'codelander: %s\n' "$*" >&2; exit 1; }

need_python() {
  command -v python3 >/dev/null 2>&1 || die "python3 is required (3.8+). Install it, then re-run."
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' || die "python3 3.8+ is required."
}

# Replace (or remove) the Codelander block in a markdown file, keeping everything else.
upsert_block() {
  local file="$1" adapter="${2:-adapters/AGENTS.md}" src="$2"
  mkdir -p "$(dirname "$file")"
  touch "$file"
  python3 - "$file" "$src" "$START" "$END" "$UNINSTALL" <<'PY'
import re, sys
path, src, start, end, uninstall = sys.argv[1:6]
text = open(path, encoding="utf-8").read()
text = re.sub(r"\n*" + re.escape(start) + r".*?" + re.escape(end) + r"\n?", "\n", text, flags=re.S).rstrip("\n")
if uninstall != "1":
    block = open(src, encoding="utf-8").read().strip()
    text = (text + "\n\n" if text else "") + start + "\n" + block + "\n" + end
open(path, "w", encoding="utf-8").write(text + "\n" if text else "")
PY
}

install_claude() {
  need_python
  command -v claude >/dev/null 2>&1 || die "Claude Code CLI not found. Install it, or inside Claude Code run: /plugin marketplace add $REPO"
  if [[ $UNINSTALL == 1 ]]; then
    claude plugin uninstall codelander@codelander || true
    claude plugin marketplace remove codelander || true
    say "Removed the Codelander plugin. Memory is kept in ~/.codelander (delete it to forget everything)."
    return
  fi
  claude plugin marketplace add "$REPO"
  claude plugin install codelander@codelander
  say "Installed. Start a new Claude Code session; run /codelander:status to check."
}

install_skill() {
  local dest="$HOME/.claude/skills/codelander"
  if [[ $UNINSTALL == 1 ]]; then rm -rf "$dest"; say "Removed $dest"; return; fi
  mkdir -p "$dest"
  cp -R "$REPO/skills/codelander/." "$dest/"
  rm -rf "$dest/scripts/__pycache__"
  say "Skill installed to $dest. Say \"codelander\" in a session to use it. (No hooks: use './install.sh claude' for the guard, proof gate and memory.)"
}

install_agents_file() {
  need_python
  local file="$1" adapter="${2:-adapters/AGENTS.md}"
  upsert_block "$file" "$REPO/$adapter"
  if [[ $UNINSTALL == 1 ]]; then say "Removed Codelander rules from $file"; else say "Codelander rules added to $file"; fi
}

install_cursor() {
  local dir="${DIR_ARG:-$PWD}/.cursor/rules"
  local rule="$dir/codelander.mdc" source="$REPO/adapters/cursor/codelander.mdc"
  if [[ -e "$rule" ]] && ! cmp -s "$source" "$rule"; then
    # Recognize previously shipped rules (0.5, 0.6, 0.7) by their complete content hash.
    local digest
    digest=$(python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$rule")
    [[ "$digest" == "ee504e6082a3c7acfe803459f838ee44da6e6cb1110541ffbd95b16559b2f10c" ||
       "$digest" == "7d8758444eacf2ac092251232f0d3db8264c1b938a3ae64f3121acbf3084932c" ||
       "$digest" == "b794373005ce75396a7b6df9d8189cfc6f9b0e9502375c0c0650a19759003936" ]] || die "Existing Cursor rule differs from the bundled version: $rule. Back it up or merge it manually."
  fi
  if [[ $UNINSTALL == 1 ]]; then rm -f "$rule"; say "Removed $rule"; return; fi
  mkdir -p "$dir"
  cp "$REPO/adapters/cursor/codelander.mdc" "$dir/codelander.mdc"
  say "Cursor rule installed: $dir/codelander.mdc"
}

install_opencode() {
  local dir="${DIR_ARG:-${XDG_CONFIG_HOME:-$HOME/.config}/opencode}/plugins"
  local dst="$dir/codelander.js" src="$REPO/adapters/opencode/dist/codelander.js"
  if [[ $UNINSTALL == 1 ]]; then rm -f "$dst"; say "Removed $dst"; return; fi
  [[ -f "$src" ]] || die "missing $src (run scripts/build_adapters.py)"
  if [[ -e "$dst" ]] && ! head -1 "$dst" | grep -q "Generated from adapters/opencode"; then
    die "$dst exists and is not a Codelander file; not overwriting"
  fi
  mkdir -p "$dir"
  cp "$src" "$dst"
  say "Installed $dst. OpenCode loads it on the next start."
  say "Headless runs with the proof gate: codelander oc -m opencode/glm-5.3-flash-free \"your task\""
}

install_cli() {
  need_python
  local bin="$HOME/.local/bin"
  if [[ $UNINSTALL == 1 ]]; then rm -f "$bin/codelander"; say "Removed $bin/codelander"; return; fi
  mkdir -p "$bin"
  chmod +x "$REPO/scripts/codelander.py" "$REPO/skills/codelander/scripts/"*.py "$REPO/hooks/"*.py
  ln -sf "$REPO/scripts/codelander.py" "$bin/codelander"
  say "Installed $bin/codelander. Try: codelander status"
  case ":$PATH:" in *":$bin:"*) ;; *) say "Note: $bin is not on your PATH. Add: export PATH=\"$bin:\$PATH\"";; esac
}

case "$TARGET" in
  claude) install_claude ;;
  skill) install_skill ;;
  codex) install_agents_file "${DIR_ARG:-$HOME/.codex}/AGENTS.md" adapters/codex/AGENTS.md ;;
  agents) install_agents_file "${DIR_ARG:-$PWD}/AGENTS.md" ;;
  cursor) install_cursor ;;
  opencode) install_opencode ;;
  cli) install_cli ;;
  all) install_claude; install_cli ;;
  *) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
