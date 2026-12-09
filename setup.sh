#!/bin/bash

echo "========================================"
echo "AI Template Engine - Quick Setup"
echo "========================================"
echo

echo "Checking prerequisites..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8+ from https://python.org"
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "ERROR: Node.js is not installed"
    echo "Please install Node.js 16+ from https://nodejs.org"
    exit 1
fi

# Check if Ollama is running
echo "Checking Ollama connection..."
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "WARNING: Ollama is not running"
    echo "Please install Ollama from https://ollama.ai and run:"
    echo "  ollama serve"
    echo "  ollama pull mistral"
    echo
    read -p "Continue anyway? (y/n): " continue
    if [[ ! $continue =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo
echo "Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing Python dependencies..."
pip install -r requirements.txt

echo
echo "Setting up frontend..."
cd ../frontend

echo "Installing Node.js dependencies..."
npm install

echo
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo
echo "To start the application:"
echo
echo "1. Backend (Terminal 1):"
echo "   cd backend"
echo "   ./run.sh"
echo
echo "2. Frontend (Terminal 2):"
echo "   cd frontend"
echo "   npm run dev"
echo
echo "3. Open browser:"
echo "   http://localhost:3000"
echo
echo "Make sure Ollama is running with:"
echo "   ollama serve"
echo "   ollama pull mistral"
echo
