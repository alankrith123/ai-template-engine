@echo off
REM Start the API with auto-reload. Run ..\setup.bat once first.
cd /d "%~dp0"
call .venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
