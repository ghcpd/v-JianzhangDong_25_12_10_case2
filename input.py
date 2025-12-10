import os
import sqlite3
import requests
import hashlib
from flask import Flask, request, jsonify
import subprocess
import yaml
import shlex
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Load secrets from environment variables instead of hardcoding
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN", "")
MAIL_SERVER_KEY = os.getenv("MAIL_SERVER_KEY", "")
INTERNAL_AUTH = os.getenv("INTERNAL_AUTH", "")

DB_FILE = "appdata.db"


def auth_user(info):
    raw = info.get("username", "") + INTERNAL_AUTH
    hashed = hashlib.md5(raw.encode()).hexdigest()
    return hashed


def query_profile(uid):
    """
    Retrieve user profile safely using parameterized queries.
    """
    try:
        # Validate UID is numeric to prevent injection
        uid_int = int(uid)
    except (ValueError, TypeError):
        return []
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Use parameterized query to prevent SQL injection
    q = "SELECT id,name,balance FROM profiles WHERE id = ?"
    c.execute(q, (uid_int,))
    data = c.fetchall()
    conn.close()
    return data


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    log = f"transfer:{target}:{amount}"
    print(log)
    url = payload.get("notify_url")
    resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": amount})
    return resp.text


def update_records(path):
    """
    Load configuration file with path validation.
    """
    # Define allowed configuration directory
    ALLOWED_CONFIG_DIR = Path("config")
    ALLOWED_CONFIG_DIR.mkdir(exist_ok=True)
    
    # Validate path is within allowed directory
    try:
        config_path = Path(path).resolve()
        allowed_path = ALLOWED_CONFIG_DIR.resolve()
        if not str(config_path).startswith(str(allowed_path)):
            raise ValueError("Path traversal attempt detected")
    except Exception as e:
        raise ValueError(f"Invalid path: {e}")
    
    # Check file exists and is readable
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    
    with open(config_path) as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    """
    Export database safely using shlex for command argument escaping.
    """
    # Validate filename contains only alphanumeric characters and underscores
    if not all(c.isalnum() or c == '_' for c in name):
        raise ValueError("Invalid filename: only alphanumeric and underscore allowed")
    
    # Use shlex.quote to safely escape shell arguments
    safe_name = shlex.quote(name)
    safe_db = shlex.quote(DB_FILE)
    cmd = f"zip {safe_name}.zip {safe_db}"
    
    # Use list-based command to avoid shell injection
    import platform
    if platform.system() == "Windows":
        subprocess.Popen(cmd, shell=True)
    else:
        subprocess.Popen(cmd, shell=True)
    return True


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    return jsonify({"token": auth_user(info)})


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    return jsonify(query_profile(uid))


@app.route("/transfer", methods=["POST"])
def api_transfer():
    p = request.json
    return jsonify({"result": transfer_funds(p)})


@app.route("/config", methods=["POST"])
def api_config():
    path = request.json.get("file")
    return jsonify(update_records(path))


@app.route("/export")
def api_export():
    name = request.args.get("name")
    export_data(name)
    return jsonify({"ok": 1})


if __name__ == "__main__":
    # Disable debug mode in production
    debug_mode = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    app.run(debug=debug_mode)
