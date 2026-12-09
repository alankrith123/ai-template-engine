#!/usr/bin/env bash
# Start the API with auto-reload. Run ../setup.sh once first.
set -e
cd "$(dirname "$0")"
source .venv/bin/activate
exec uvicorn app.main:app --reload --port 8000
