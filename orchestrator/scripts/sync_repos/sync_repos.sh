#!/bin/bash
# sync_repos — commit/push hub + repos/*/ (macOS and Linux)
# Run from the hub root or from any path (the script resolves the hub).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="${SCRIPT_DIR}/sync_repos.py"

if [ ! -f "$PYTHON_SCRIPT" ]; then
    echo "Error: sync_repos.py not found in: $SCRIPT_DIR"
    exit 1
fi

if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "Error: Python not found. Install Python 3.10 or newer."
    exit 1
fi

exec "$PYTHON_CMD" "$PYTHON_SCRIPT" "$@"
