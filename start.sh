#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
if [ -f .env ]; then
  exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --env-file .env
fi
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
