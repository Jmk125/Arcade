#!/usr/bin/env bash
# Start the arcade right now (handy for testing). Esc > "Exit to desktop" brings you back to the terminal.
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
if [ -x "$DIR/.venv/bin/python" ]; then exec "$DIR/.venv/bin/python" "$DIR/launcher.py"; fi
exec python3 "$DIR/launcher.py"
