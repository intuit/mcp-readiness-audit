#!/usr/bin/env bash
# Install the mcp-readiness-audit skill for an AI coding tool.
# Usage: scripts/install.sh --tool <claude|codex|cursor|gemini|copilot|agents|all> [--scope user|project] [--target <repo>] [--link] [--dry-run]
#
# The skill is the Agent Skills directory plugin/skills/mcp-readiness-audit. This script only copies
# (or symlinks with --link) it into the directory each tool scans for skills. Paths follow each tool's
# documented convention (verified against each vendor's docs on 2026-11-19; see docs/SUPPORTED_TOOLS.md).
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/plugin/skills/mcp-readiness-audit"
NAME="mcp-readiness-audit"
TOOL="" SCOPE="project" TARGET="$PWD" LINK=0 DRY=0

usage() { sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
while [ $# -gt 0 ]; do
  case "$1" in
    --tool)    TOOL="${2:-}"; shift 2 ;;
    --scope)   SCOPE="${2:-}"; shift 2 ;;
    --target)  TARGET="${2:-}"; shift 2 ;;
    --link)    LINK=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) usage 0 ;;
    *) echo "unknown argument: $1" >&2; usage 2 ;;
  esac
done
[ -n "$TOOL" ] || { echo "--tool is required" >&2; usage 2; }
case "$SCOPE" in user|project) ;; *) echo "--scope must be user or project" >&2; exit 2 ;; esac
[ -f "$SRC/SKILL.md" ] || { echo "skill source not found: $SRC" >&2; exit 1; }
if [ "$SCOPE" = project ]; then
  [ -d "$TARGET" ] || { echo "--target is not a directory: $TARGET" >&2; exit 1; }
  TARGET="$(cd "$TARGET" && pwd)"
  ROOT="$TARGET"
else
  ROOT="$HOME"
fi

# Destination skills directory, relative to ROOT.
dest_for() {
  case "$1" in
    claude)  echo ".claude/skills" ;;
    codex)   echo ".agents/skills" ;;
    cursor)  echo ".cursor/skills" ;;
    gemini)  echo ".gemini/skills" ;;
    copilot) if [ "$SCOPE" = user ]; then echo ".copilot/skills"; else echo ".github/skills"; fi ;;
    agents)  echo ".agents/skills" ;;      # shared cross-tool location
    *) return 1 ;;
  esac
}

install_one() {
  local tool="$1" rel dest
  rel="$(dest_for "$tool")" || { echo "unknown tool: $tool" >&2; exit 2; }
  dest="$ROOT/$rel/$NAME"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    echo "skip $tool: $dest already exists (remove it first to reinstall)"
    return 0
  fi
  if [ "$DRY" = 1 ]; then echo "[dry-run] $tool -> $dest"; return 0; fi
  mkdir -p "$ROOT/$rel"
  if [ "$LINK" = 1 ]; then ln -s "$SRC" "$dest"; else cp -R "$SRC" "$dest"; fi
  echo "installed $tool -> $dest"
}

if [ "$TOOL" = all ]; then
  # .agents/skills is read by Codex, Cursor, Gemini CLI and Copilot; .claude/skills by Claude Code.
  # Installing into each tool's own directory as well would make Cursor and Copilot load duplicate copies.
  for t in claude agents; do install_one "$t"; done
else
  install_one "$TOOL"
fi

if [ "$TOOL" = cursor ]; then
  echo "note: Cursor builds without Agent Skills support can use adapters/cursor/mcp-readiness-audit.mdc (copy to .cursor/rules/)."
fi
