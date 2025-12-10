import os
import re
import sqlite3
import requests
import hmac
import hashlib
from flask import Flask, request, jsonify, abort
import yaml
import zipfile
import tempfile
import logging
from urllib.parse import urlparse

app = Flask(__name__)

# Secrets moved to environment variables
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
INTERNAL_AUTH_SECRET = os.environ.get("INTERNAL_AUTH_SECRET")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN")
DB_FILE = os.environ.get("DB_FILE", "appdata.db")
ALLOWED_PAYMENT_HOSTS = os.environ.get("ALLOWED_PAYMENT_HOSTS", "").split(",") if os.environ.get("ALLOWED_PAYMENT_HOSTS") else []

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def auth_user(info):
    # Use HMAC SHA256 with a server-side secret
    username = info.get("username", "")
    if not INTERNAL_AUTH_SECRET:
        raise RuntimeError("Internal auth secret not configured")
    return hmac.new(INTERNAL_AUTH_SECRET.encode(), username.encode(), hashlib.sha256).hexdigest()


def query_profile(uid):
    # Parameterized SQL to prevent SQL injection
    if not isinstance(uid, str):
        raise ValueError("uid must be a string")
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
        data = [dict(row) for row in c.fetchall()]
    return data


def is_allowed_notify_url(url):
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("https", "http"):
            return False
        host = parsed.hostname
        if not ALLOWED_PAYMENT_HOSTS:
            # If no allowlist configured, disallow to be safe
            return False
        return host in ALLOWED_PAYMENT_HOSTS
    except Exception:
        return False


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")
    logger.info("transfer:%s:%s", target, amount)
    if not url or not is_allowed_notify_url(url):
        raise ValueError("notify_url not allowed")
    # Use configured token and short timeout
    token = PAYMENT_TOKEN
    if not token:
        raise RuntimeError("Payment token not configured")
    resp = requests.post(url, json={"token": token, "amount": amount}, timeout=5)
    resp.raise_for_status()
    return resp.text


def update_records(filename):
    # Only allow files in a dedicated configs directory
    base_dir = os.path.abspath(os.environ.get("CONFIG_DIR", "configs"))
    safe_name = os.path.basename(filename or "")
    if not safe_name:
        raise ValueError("Invalid filename")
    if not safe_name.endswith(('.yaml', '.yml')):
        raise ValueError("Only yaml files allowed")
    full_path = os.path.abspath(os.path.join(base_dir, safe_name))
    if os.path.commonpath([base_dir, full_path]) != base_dir:
        raise ValueError("Path traversal detected")
    with open(full_path) as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    # sanitize name: allow only alphanumeric, dash and underscore
    if not name or not re.match(r"^[A-Za-z0-9_-]+$", name):
        raise ValueError("Invalid archive name")
    tmpdir = tempfile.gettempdir()
    zip_path = os.path.join(tmpdir, f"{name}.zip")
    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(DB_FILE, arcname=os.path.basename(DB_FILE))
    return zip_path


def require_admin(fn):
    def wrapper(*args, **kwargs):
        token = request.headers.get('X-Admin-Token')
        if not ADMIN_TOKEN or token != ADMIN_TOKEN:
            abort(403)
        return fn(*args, **kwargs)
    wrapper.__name__ = fn.__name__
    return wrapper


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    try:
        token = auth_user(info)
        return jsonify({"token": token})
    except Exception as e:
        logger.exception("Auth error")
        return jsonify({"error": "authentication failed"}), 400


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    try:
        return jsonify(query_profile(uid))
    except Exception as e:
        logger.exception("Profile error")
        return jsonify({"error": "invalid request"}), 400


@app.route("/transfer", methods=["POST"])
def api_transfer():
    p = request.json
    try:
        result = transfer_funds(p)
        return jsonify({"result": result})
    except Exception as e:
        logger.exception("Transfer error")
        return jsonify({"error": "transfer failed"}), 400


@app.route("/config", methods=["POST"]) 
@require_admin
def api_config():
    path = request.json.get("file")
    try:
        return jsonify(update_records(path))
    except Exception as e:
        logger.exception("Config update failed")
        return jsonify({"error": "update failed"}), 400


@app.route("/export")
@require_admin
def api_export():
    name = request.args.get("name")
    try:
        zip_path = export_data(name)
        return jsonify({"ok": 1, "path": zip_path})
    except Exception as e:
        logger.exception("Export failed")
        return jsonify({"error": "export failed"}), 400


if __name__ == "__main__":
    app.run(debug=False)

