#!/usr/bin/env bash
# One-shot: venv, install kit, start API, smoke, baseline run, damage report. Needs Python 3.11+.
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python)
[ -d .venv ] || $PY -m venv .venv
source .venv/bin/activate
[ -f .env ] && source .env
pip install -q -e .
if ! curl -s localhost:8000/health >/dev/null 2>&1; then
  nohup hackathon-api > api.log 2>&1 &
  echo "mock API starting on http://localhost:8000 (log: api.log)"; sleep 3
fi
hackathon-smoke
echo
echo "OK. Next: cp examples/skeleton.py mine.py, fill in the TODOs, python mine.py, hackathon-inspect"
