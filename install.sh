#!/bin/bash
# AmneziaWG Panel Installation Script

set -e

echo "======================================"
echo "AmneziaWG Web Panel v2.0 Installer"
echo "======================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed."
    exit 1
fi

echo "✓ Python found: $(python3 --version)"

# Create virtual environment if it doesn't exist
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

if [ ! -d "$VENV_DIR" ]; then
    echo ""
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

# Install Flask in virtual environment
echo ""
echo "Installing Flask..."
pip install flask --quiet
echo "✓ Flask installed"

# Create admin user
echo ""
echo "Create administrator account:"
read -p "Username: " ADMIN_USER
read -s -p "Password: " ADMIN_PASS
echo ""

if [ -z "$ADMIN_USER" ] || [ -z "$ADMIN_PASS" ]; then
    echo "Error: Username and password cannot be empty."
    exit 1
fi

cd "$SCRIPT_DIR"

# Initialize database and create admin
python3 app.py --init-admin "${ADMIN_USER}:${ADMIN_PASS}"

echo ""
echo "======================================"
echo "Installation completed!"
echo "======================================"
echo ""
echo "To start the panel, run:"
echo "  source venv/bin/activate"
echo "  python3 app.py --host 0.0.0.0 --port 5000"
echo ""
echo "Or use the start script:"
echo "  ./start.sh"
echo ""
echo "Then open in browser: http://your-server-ip:5000"
echo ""
echo "Login with:"
echo "  Username: ${ADMIN_USER}"
echo "  Password: [your password]"
echo ""
