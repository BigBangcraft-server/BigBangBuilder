#!/usr/bin/env bash
set -eu
cd "$(dirname "$(realpath "$0")")/.."
test -x "$PWD/.venv/bin/python" && test -x "$PWD/build/view" || { echo 'Execute tools/setup.sh'; exit 1; }
target="$HOME/.agents/skills/bigbangbuilder"
if [ -e "$target" ] || [ -L "$target" ]; then
  test "$(realpath "$target")" = "$PWD/skill" || { echo 'Uma outra skill já usa este nome.'; exit 2; }
fi
if codex mcp get bigbangbuilder --json >/dev/null 2>&1; then
  codex mcp get bigbangbuilder --json | .venv/bin/python -c 'import sys,json;sys.exit(json.load(sys.stdin)["transport"]["command"]!=sys.argv[1])' "$PWD/bigbangbuilder" || { echo 'Outro MCP já usa este nome.'; exit 2; }
else
  codex mcp add bigbangbuilder -- "$PWD/bigbangbuilder"
fi
mkdir -p "$(dirname "$target")"
if [ ! -L "$target" ]; then ln -s "$PWD/skill" "$target"; fi
codex mcp get bigbangbuilder
