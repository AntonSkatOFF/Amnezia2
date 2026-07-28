#!/bin/bash
# AmneziaWG Panel Start Script

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

# Check if virtual environment exists
if [ ! -d "$VENV_DIR" ]; then
    echo "Error: Virtual environment not found."
    echo "Please run ./install.sh first to install the panel."
    exit 1
fi

# Activate virtual environment
source "$VENV_DIR/bin/activate"

# Start the application
echo "Starting AmneziaWG Web Panel..."
python3 app.py --host 0.0.0.0 --port 5000
