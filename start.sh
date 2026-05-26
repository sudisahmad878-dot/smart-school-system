#!/bin/bash
echo "============================================================"
echo "  Al-Noor Academy — School Management System"
echo "============================================================"
echo ""

# Step 1: Install Python packages
echo "[1/3] Installing Python packages..."
pip install -r requirements.txt --quiet
if [ $? -ne 0 ]; then
    echo "ERROR: pip install failed. Make sure Python 3 and pip are installed."
    exit 1
fi
echo "      Done."
echo ""

# Step 2: Set up database and admin user
echo "[2/3] Setting up database and admin account..."
python3 reset_admin.py
if [ $? -ne 0 ]; then
    echo "ERROR: Database setup failed. Is MySQL running?"
    exit 1
fi
echo ""

# Step 3: Start the Flask application
echo "[3/3] Starting Flask server..."
echo ""
echo "  Open your browser at:  http://localhost:5000"
echo "  Username : admin"
echo "  Password : Admin@123"
echo ""
python3 run.py
