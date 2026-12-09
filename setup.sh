#!/usr/bin/env bash
# One-time local setup: backend virtual environment + frontend packages.
set -e
cd "$(dirname "$0")"

command -v python3 >/dev/null || { echo "Python 3.10+ is required: https://python.org"; exit 1; }
command -v node >/dev/null || { echo "Node.js 20.9+ is required: https://nodejs.org"; exit 1; }

echo "==> Backend"
cd backend
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip >/dev/null
# CPU-only PyTorch is much smaller; remove the index URL if you want GPU support.
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0
pip install -r requirements-dev.txt
[ -f .env ] || cp .env.example .env
deactivate
cd ..

echo "==> Frontend"
cd frontend
npm ci --no-audit --no-fund
cd ..

cat <<'EOF'

Setup complete. Start the app in two terminals:
  1) ./backend/run.sh            (API on http://localhost:8000)
  2) cd frontend && npm run dev  (app on http://localhost:3000)

For a local model:   ollama pull gemma3
For Gemini instead:  set GEMINI_API_KEY in backend/.env
EOF
