#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="${SCRIPT_DIR}/import_toolkit.py"
if [ ! -f "$PYTHON_SCRIPT" ]; then
  echo "Error: import_toolkit.py not found in: $SCRIPT_DIR"
  exit 1
fi
if command -v python3 &>/dev/null; then
  exec python3 "$PYTHON_SCRIPT" "$@"
elif command -v python &>/dev/null; then
  exec python "$PYTHON_SCRIPT" "$@"
fi
echo "Error: python3 not found"
exit 1