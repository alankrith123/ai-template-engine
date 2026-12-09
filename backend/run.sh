#!/bin/bash

# Backend run script for AI Template Engine

echo "Starting AI Template Engine Backend..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || venv\Scripts\activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create storage directories
echo "Creating storage directories..."
mkdir -p storage/uploads
mkdir -p storage/exports

# Check if Ollama is running
echo "Checking Ollama connection..."
curl -s http://localhost:11434/api/tags > /dev/null
if [ $? -eq 0 ]; then
    echo "✓ Ollama is running"
else
    echo "⚠ Warning: Ollama is not running. Please start Ollama with Mistral model for full functionality."
    echo "  Run: ollama pull mistral"
fi

# Start the server
echo "Starting FastAPI server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
