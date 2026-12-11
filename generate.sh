#!/usr/bin/env bash
# Cross-platform launcher for the TerraTCG Card Art Generator.
# It uses the Python environment supplied in $PYTHON when available; if Pillow
# is missing, it creates a project-local .venv and installs requirements there.

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON:-python3}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "Python 3 was not found. Install Python 3.10 or newer and make sure python3 is on your PATH."
    exit 1
fi

if ! "$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    echo "Python 3.10 or newer is recommended. The selected interpreter is too old or could not be started."
    echo "Selected interpreter: $PYTHON_BIN"
    exit 1
fi

PYTHON_RUN="$PYTHON_BIN"

if ! "$PYTHON_RUN" -c 'import PIL' >/dev/null 2>&1; then
    VENV_DIR="$SCRIPT_DIR/.venv"
    VENV_PYTHON="$VENV_DIR/bin/python"

    if [ ! -x "$VENV_PYTHON" ]; then
        echo "Pillow is not installed in $PYTHON_BIN. Creating a local Python environment..."
        if ! "$PYTHON_BIN" -m venv "$VENV_DIR"; then
            echo "Could not create the local virtual environment. Install Python's venv component,"
            echo "or install Pillow manually in your Python environment and run this launcher again."
            exit 1
        fi
    fi

    PYTHON_RUN="$VENV_PYTHON"
    if ! "$PYTHON_RUN" -c 'import PIL' >/dev/null 2>&1; then
        echo "Installing required packages from requirements.txt..."
        "$PYTHON_RUN" -m pip install -r "$SCRIPT_DIR/requirements.txt"
    fi
fi

echo "Generating TerraTCG card textures..."
exec "$PYTHON_RUN" "$SCRIPT_DIR/generate_cards.py" --overwrite --previews "$@"
