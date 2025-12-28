#!/bin/bash

# 1. Create/Activate virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate venv (handle Windows Git Bash and Linux/Mac)
if [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# 2. Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Install Playwright browsers if not already present
if [ ! -d "venv/Lib/site-packages/playwright" ] && [ ! -d "venv/lib/python3.*/site-packages/playwright" ]; then 
    echo "Installing Playwright browsers..."
    playwright install
else
    # Check if we can run playwright, if not install. 
    # A simple check is to just run install, it skips if already installed generally, 
    # but to save time we can assume if requirements installed we might need browsers.
    # We'll just run it to be safe as per requirements.
    playwright install chromium
fi

# 3. Start web server
echo "Starting server on http://localhost:8000"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
