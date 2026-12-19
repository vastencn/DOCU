#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -x "$SCRIPT_DIR/.venv/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v python3)"
elif command -v python >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v python)"
else
    echo "[ERROR] Python 3 was not found in your PATH." >&2
    echo "Please install Python 3.9+ (and python3-tk on Debian/Ubuntu)." >&2
    exit 1
fi

echo "Starting DOCU using $PYTHON_BIN..."
exec "$PYTHON_BIN" "$SCRIPT_DIR/main.py" "$@"
