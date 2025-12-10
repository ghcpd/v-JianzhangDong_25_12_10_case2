#!/bin/bash
set -e

echo "========================================="
echo "Setting up Flask Security Audit Environment"
echo "========================================="

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "Installing dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo "Creating necessary directories..."
mkdir -p logs config

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file with environment variables..."
    cat > .env << EOF
# Flask Configuration
FLASK_APP=input.py
FLASK_DEBUG=False

# API Secrets (Replace with actual values)
PAYMENT_TOKEN=tok_production_your_token_here
MAIL_SERVER_KEY=mail_srv_key_your_key_here
INTERNAL_AUTH=admin_internal_your_auth_here
EOF
    echo "Created .env file - please update with actual values"
fi

# Initialize SQLite database for testing
echo "Initializing test database..."
python3 << 'EOF'
import sqlite3

DB_FILE = "appdata.db"
conn = sqlite3.connect(DB_FILE)
c = conn.cursor()

# Create profiles table if it doesn't exist
c.execute('''
    CREATE TABLE IF NOT EXISTS profiles (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        balance REAL NOT NULL
    )
''')

# Insert test data
c.execute("DELETE FROM profiles")
c.execute("INSERT INTO profiles (id, name, balance) VALUES (1, 'John Doe', 1000.00)")
c.execute("INSERT INTO profiles (id, name, balance) VALUES (2, 'Jane Smith', 2500.00)")

conn.commit()
conn.close()
print("Database initialized successfully")
EOF

echo "========================================="
echo "Setup completed successfully!"
echo "========================================="
echo "To activate the environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "To run tests:"
echo "  bash run_test.sh"
echo ""
echo "To run automatic testing:"
echo "  python auto_test.py"
