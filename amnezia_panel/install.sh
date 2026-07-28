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

# Install Flask
echo ""
echo "Installing Flask..."
pip3 install flask --quiet
echo "✓ Flask installed"

# Create admin user
echo ""
echo "Create administrator account:"
read -p "Username: " ADMIN_USER
read -s -p "Password: " ADMIN_PASS
echo ""

cd "$(dirname "$0")"

# Initialize database and create admin
python3 app.py --init-admin "${ADMIN_USER}:${ADMIN_PASS}"

echo ""
echo "======================================"
echo "Installation completed!"
echo "======================================"
echo ""
echo "To start the panel, run:"
echo "  python3 app.py --host 0.0.0.0 --port 5000"
echo ""
echo "Then open in browser: http://your-server-ip:5000"
echo ""
echo "Login with:"
echo "  Username: ${ADMIN_USER}"
echo "  Password: [your password]"
echo ""
