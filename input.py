import os
import sqlite3
import requests
import hashlib
import hmac
import logging
import secrets
import re
from urllib.parse import urlparse
from flask import Flask, request, jsonify
import subprocess
import yaml

app = Flask(__name__)

# Load secrets/configuration from environment. DO NOT hardcode secrets.
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
# INTERNAL_AUTH_KEY is used for signing/verifying internal tokens
INTERNAL_AUTH_KEY = os.environ.get("INTERNAL_AUTH_KEY")
# OPTIONAL: allowlist of allowed notify hosts (comma separated)
NOTIFY_ALLOWLIST = [h.strip() for h in os.environ.get("NOTIFY_ALLOWLIST", "").split(",") if h.strip()]
# SECRET used to sign outgoing notifications instead of sending PAYMENT_TOKEN
NOTIFY_SECRET = os.environ.get("NOTIFY_SECRET")
# Admin API key required for privileged endpoints
ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY")

DB_FILE = os.environ.get("DB_FILE", "appdata.db")
CONFIG_DIR = os.path.abspath(os.environ.get("CONFIG_DIR", "configs"))
EXPORT_DIR = os.path.abspath(os.environ.get("EXPORT_DIR", "exports"))

# Ensure directories exist
os.makedirs(CONFIG_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def auth_user(info):
    """Create a secure HMAC-SHA256 token for a username using a server-side secret.
    Returns None when input or secret is missing.
    """
    username = info.get("username", "") if isinstance(info, dict) else None
    if not username or not INTERNAL_AUTH_KEY:
        return None
    return hmac.new(INTERNAL_AUTH_KEY.encode(), username.encode(), hashlib.sha256).hexdigest()


def query_profile(uid):
    # Use parameterized queries to avoid SQL injection
    if uid is None:
        return []
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            c = conn.cursor()
            c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
            rows = c.fetchall()
            return [dict(r) for r in rows]
    except sqlite3.Error as e:
        logging.exception("DB error in query_profile")
        return []
    finally:
        conn.close()


def _is_valid_notify_url(url):
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    # require https only
    if parsed.scheme != "https":
        return False
    host = parsed.hostname
    if not host:
        return False
    # If allowlist is configured, enforce it strictly
    if NOTIFY_ALLOWLIST:
        return host in NOTIFY_ALLOWLIST
    # disallow local/private addresses by simple heuristic
    if re.match(r"^(127\\.|localhost$)", host, re.I):
        return False
    return True


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")

    logging.info("transfer requested: target=%s amount=%s", target, amount)

    if not _is_valid_notify_url(url):
        logging.warning("Rejected invalid notify_url: %s", url)
        raise ValueError("invalid notify_url")

    # Build a notification without sending PAYMENT_TOKEN. Instead sign the data.
    signature = None
    if NOTIFY_SECRET:
        payload_bytes = f"{target}:{amount}".encode()
        signature = hmac.new(NOTIFY_SECRET.encode(), payload_bytes, hashlib.sha256).hexdigest()

    headers = {"Content-Type": "application/json"}
    if signature:
        headers["X-Notification-Signature"] = signature

    try:
        resp = requests.post(url, json={"amount": amount}, headers=headers, timeout=5)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        logging.exception("Failed to notify on transfer")
        raise


def update_records(path):
    """Only allow loading YAML from the configured CONFIG_DIR to prevent arbitrary file reads."""
    if not isinstance(path, str):
        raise ValueError("file path must be a string")

    requested = os.path.abspath(os.path.join(CONFIG_DIR, path))
    # Prevent directory traversal
    if not requested.startswith(CONFIG_DIR + os.sep) and requested != CONFIG_DIR:
        raise ValueError("invalid configuration file path")

    if not os.path.exists(requested):
        raise FileNotFoundError("configuration file not found")

    with open(requested, "rb") as f:
        # yaml.safe_load already safe for basic use
        cfg = yaml.safe_load(f)
    return cfg


def _sanitize_filename(name):
    # allow letters, numbers, dash, underscore only
    if not isinstance(name, str) or not re.match(r"^[A-Za-z0-9_-]{1,64}$", name):
        raise ValueError("invalid export name")
    return name


def export_data(name):
    """Safely create a zip archive containing the database in EXPORT_DIR.
    Does not invoke a shell or external program.
    """
    safe_name = _sanitize_filename(name)
    out_path = os.path.join(EXPORT_DIR, f"{safe_name}.zip")
    import zipfile

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        # Add DB_FILE but ensure path is an absolute path to the DB_FILE location
        db_path = os.path.abspath(DB_FILE)
        if not os.path.exists(db_path):
            raise FileNotFoundError("database file not found")
        zf.write(db_path, arcname=os.path.basename(db_path))
    return out_path


def require_api_key(func):
    from functools import wraps

    @wraps(func)
    def wrapper(*a, **k):
        key = request.headers.get("X-API-KEY")
        if not ADMIN_API_KEY or not key or not secrets.compare_digest(key, ADMIN_API_KEY):
            return jsonify({"error": "unauthorized"}), 401
        return func(*a, **k)

    return wrapper


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json or {}
    token = auth_user(info)
    if not token:
        return jsonify({"error": "invalid request"}), 400
    return jsonify({"token": token})


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    return jsonify(query_profile(uid))


@app.route("/transfer", methods=["POST"])
@require_api_key
def api_transfer():
    p = request.json or {}
    try:
        result = transfer_funds(p)
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/config", methods=["POST"])
@require_api_key
def api_config():
    data = request.json or {}
    path = data.get("file")
    try:
        cfg = update_records(path)
        return jsonify(cfg)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/export")
@require_api_key
def api_export():
    name = request.args.get("name")
    try:
        path = export_data(name)
        return jsonify({"ok": 1, "path": path})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    # Don't enable debug mode by default in production. Use env var DEBUG=1 to set debug mode intentionally.
    debug_mode = bool(int(os.environ.get("DEBUG", "0")))
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    app.run(debug=debug_mode, host=host, port=port)
