#!/usr/bin/env bash
# Mac / Linux: ./run.sh   then open http://localhost:8000
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
python server/app.py
