#!/bin/bash
# Mac: double-click this file to start the simulator (or run ./start.command in Terminal).
# It opens http://127.0.0.1:5050 in your browser. Close this window (or press Ctrl+C) to stop it.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
  echo "First run: setting up Python and Flask (needs internet once)..."
  python3 -m venv .venv && .venv/bin/python -m pip install -q -r requirements.txt || {
    echo "Setup failed. Is Python 3 installed?  https://www.python.org/downloads/"; read -r; exit 1; }
fi
(sleep 2; open "http://127.0.0.1:5050") &
.venv/bin/python app.py
