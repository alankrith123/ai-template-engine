@echo off
REM One-time local setup: backend virtual environment + frontend packages.
cd /d "%~dp0"

where python >nul 2>&1 || (echo Python 3.10+ is required: https://python.org & exit /b 1)
where node >nul 2>&1 || (echo Node.js 20.9+ is required: https://nodejs.org & exit /b 1)

echo ==^> Backend
cd backend
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip >nul
REM CPU-only PyTorch is much smaller; remove the index URL if you want GPU support.
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0 || exit /b 1
pip install -r requirements-dev.txt || exit /b 1
if not exist .env copy .env.example .env >nul
call deactivate
cd ..

echo ==^> Frontend
cd frontend
call npm ci --no-audit --no-fund || exit /b 1
cd ..

echo.
echo Setup complete. Start the app in two terminals:
echo   1) backend\run.bat             (API on http://localhost:8000)
echo   2) cd frontend ^&^& npm run dev  (app on http://localhost:3000)
echo.
echo For a local model:   ollama pull gemma3
echo For Gemini instead:  set GEMINI_API_KEY in backend\.env
