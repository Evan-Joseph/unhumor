#!/usr/bin/env sh
# Minimal installer & uninstaller for unhumor across Antigravity, Claude Code, Codex, and Cursor.
set -eu

REPO_URL="https://github.com/Evan-Joseph/unhumor"
MARKER_BEGIN="<!-- unhumor:begin -->"
MARKER_END="<!-- unhumor:end -->"

UNINSTALL=0
if [ "${1:-}" = "--uninstall" ] || [ "${1:-}" = "-u" ]; then
  UNINSTALL=1
  shift
fi

TARGET="${1:-}"
if [ -z "$TARGET" ]; then
  echo "Usage: ./install.sh [--uninstall] <agy|claude|codex|cursor>" >&2
  exit 1
fi

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd || pwd)
TMP_CLONE=""
cleanup() {
  if [ -n "$TMP_CLONE" ] && [ -d "$TMP_CLONE" ]; then
    rm -rf "$TMP_CLONE"
  fi
}
trap cleanup EXIT

ensure_source() {
  if [ -f "$SCRIPT_DIR/rules/AGENTS.md" ] && [ -d "$SCRIPT_DIR/skills/unhumor" ]; then
    SRC_DIR="$SCRIPT_DIR"
  else
    TMP_CLONE=$(mktemp -d "${TMPDIR:-/tmp}/unhumor-src.XXXXXX")
    git clone --depth 1 --quiet "$REPO_URL.git" "$TMP_CLONE"
    SRC_DIR="$TMP_CLONE"
  fi
}

strip_marked_block() {
  file="$1"
  [ -f "$file" ] || return 0
  python3 - "$file" "$MARKER_BEGIN" "$MARKER_END" <<'PY'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
b, e = re.escape(sys.argv[2]), re.escape(sys.argv[3])
txt = p.read_text(encoding="utf-8")
new = re.sub(r"\n?" + b + r".*?" + e + r"\n?", "\n", txt, flags=re.S).rstrip()
p.write_text((new + "\n") if new else "", encoding="utf-8")
PY
}

append_marked_rules() {
  dest_file="$1"
  mkdir -p "$(dirname "$dest_file")"
  touch "$dest_file"
  strip_marked_block "$dest_file"
  {
    [ -s "$dest_file" ] && printf "\n"
    printf "%s\n" "$MARKER_BEGIN"
    cat "$SRC_DIR/rules/AGENTS.md"
    printf "%s\n" "$MARKER_END"
  } >> "$dest_file"
}

install_portable_skill_and_script() {
  skills_root="$1"
  mkdir -p "$skills_root" "$HOME/.unhumor/scripts" "$HOME/.unhumor/rules"
  rm -rf "$skills_root/unhumor"
  cp -R "$SRC_DIR/skills/unhumor" "$skills_root/unhumor"
  cp "$SRC_DIR/scripts/unhumor_ledger.py" "$HOME/.unhumor/scripts/unhumor_ledger.py"
  cp "$SRC_DIR/scripts/unhumor_views.py" "$HOME/.unhumor/scripts/unhumor_views.py"
  cp "$SRC_DIR/rules/AGENTS.md" "$HOME/.unhumor/rules/AGENTS.md"
  ln -sf "$HOME/.unhumor/scripts/unhumor_ledger.py" "$HOME/.unhumor/unhumor_ledger.py"
}

case "$TARGET" in
  agy|antigravity)
    if [ "$UNINSTALL" -eq 1 ]; then
      agy plugin uninstall unhumor
    else
      if [ -f "$SCRIPT_DIR/plugin.json" ]; then
        agy plugin install "$SCRIPT_DIR"
      else
        agy plugin install "$REPO_URL"
      fi
    fi
    ;;
  claude)
    if [ "$UNINSTALL" -eq 1 ]; then
      claude plugin uninstall unhumor@unhumor
    else
      claude plugin marketplace add Evan-Joseph/unhumor || true
      claude plugin install unhumor@unhumor
    fi
    ;;
  codex)
    CODEX_AGENTS="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"
    SKILLS_DIR="$HOME/.agents/skills"
    if [ "$UNINSTALL" -eq 1 ]; then
      strip_marked_block "$CODEX_AGENTS"
      rm -rf "$SKILLS_DIR/unhumor"
      echo "Removed unhumor rules from $CODEX_AGENTS and skill from $SKILLS_DIR/unhumor"
    else
      ensure_source
      append_marked_rules "$CODEX_AGENTS"
      install_portable_skill_and_script "$SKILLS_DIR"
      echo "Installed unhumor into $CODEX_AGENTS and $SKILLS_DIR/unhumor"
    fi
    ;;
  cursor)
    CURSOR_MDC=".cursor/rules/unhumor.mdc"
    SKILLS_DIR="$HOME/.cursor/skills"
    if [ "$UNINSTALL" -eq 1 ]; then
      rm -f "$CURSOR_MDC"
      rm -rf "$SKILLS_DIR/unhumor"
      echo "Removed $CURSOR_MDC and $SKILLS_DIR/unhumor"
    else
      ensure_source
      mkdir -p ".cursor/rules"
      {
        printf -- "---\ndescription: Unhumor peer concept alignment\nalwaysApply: true\n---\n\n"
        cat "$SRC_DIR/rules/AGENTS.md"
      } > "$CURSOR_MDC"
      install_portable_skill_and_script "$SKILLS_DIR"
      echo "Installed $CURSOR_MDC and $SKILLS_DIR/unhumor"
    fi
    ;;
  *)
    echo "Unknown target '$TARGET'. Choose: agy | claude | codex | cursor" >&2
    exit 1
    ;;
esac
