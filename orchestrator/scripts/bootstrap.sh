#!/usr/bin/env bash
# Bootstrap of hub adapters and child repos. Reads setting/ first.
# Usage: ./orchestrator/scripts/bootstrap.sh [--only ID] [--skip-pull] [--host-only]
#        [--language CODE] [--language-chat CODE] [--language-template CODE]
#        [--language-repo ID=CODE]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="${SCRIPT_DIR}/bootstrap.py"

if [[ ! -f "$PYTHON_SCRIPT" ]]; then
  echo "Error: bootstrap.py not found in: $SCRIPT_DIR" >&2
  exit 1
fi

if command -v python3 >/dev/null 2>&1; then
  PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_CMD="python"
else
  echo "Error: Python not found. Install Python 3.10 or newer." >&2
  exit 1
fi

exec "$PYTHON_CMD" "$PYTHON_SCRIPT" "$@"
