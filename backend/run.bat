@echo off
echo Starting AI Template Engine Backend...

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Create storage directories
echo Creating storage directories...
if not exist "storage\uploads" mkdir storage\uploads
if not exist "storage\exports" mkdir storage\exports

REM Check if Ollama is running
echo Checking Ollama connection...
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 (
    echo ✓ Ollama is running
) else (
    echo ⚠ Warning: Ollama is not running. Please start Ollama with Mistral model for full functionality.
    echo   Run: ollama pull mistral
)

REM Start the server
echo Starting FastAPI server...
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

pause
