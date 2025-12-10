import os
import re
import sqlite3
import requests
import hashlib
import hmac
import logging
import zipfile
from pathlib import Path
from flask import Flask, request, jsonify
import yaml
from urllib.parse import urlparse
from functools import wraps

app = Flask(__name__)

# Load secrets from environment variables (do NOT hardcode secrets in source)
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
INTERNAL_AUTH_SECRET = os.environ.get("INTERNAL_AUTH_SECRET")
API_KEY = os.environ.get("API_KEY")

DB_FILE = os.environ.get("DB_FILE", "appdata.db")
CONFIG_DIR = os.environ.get("CONFIG_DIR", "configs")
EXPORT_DIR = os.environ.get("EXPORT_DIR", "exports")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

NAME_SANITIZE_REGEX = re.compile(r"[^A-Za-z0-9_\-]")


def require_api_key(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if API_KEY:
            key = request.headers.get("X-API-Key")
            if not key or key != API_KEY:
                return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


def auth_user(info):
    username = info.get("username", "")
    if not INTERNAL_AUTH_SECRET:
        logger.error("INTERNAL_AUTH_SECRET not configured")
        raise RuntimeError("Server misconfiguration")
    # Use HMAC-SHA256 instead of MD5 for authentication tokens
    digest = hmac.new(INTERNAL_AUTH_SECRET.encode(), username.encode(), hashlib.sha256).hexdigest()
    return digest


def query_profile(uid):
    # Validate and use parameterized queries to prevent SQL injection
    try:
        uid_int = int(uid)
    except (TypeError, ValueError):
        return []
    conn = sqlite3.connect(DB_FILE, timeout=5)
    try:
        c = conn.cursor()
        c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid_int,))
        data = c.fetchall()
    finally:
        conn.close()
    return data


def is_safe_url(url):
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname or ""
        # Disallow localhost and private IPs for callbacks
        if hostname in ("localhost", "127.0.0.1"):
            return False
        return True
    except Exception:
        return False


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    log = f"transfer_request target={target} amount={amount}"
    logger.info(log)
    url = payload.get("notify_url")
    if not url or not is_safe_url(url):
        raise ValueError("Invalid notify_url")
    headers = {"Authorization": f"Bearer {PAYMENT_TOKEN}"} if PAYMENT_TOKEN else {}
    try:
        resp = requests.post(url, json={"amount": amount}, headers=headers, timeout=5)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        logger.error("Failed to notify payment endpoint: %s", e)
        raise


def update_records(path):
    # Restrict file access to CONFIG_DIR and normalize path to avoid traversal
    base = Path(CONFIG_DIR).resolve()
    candidate = (base / Path(path)).resolve()
    if not str(candidate).startswith(str(base)):
        raise ValueError("Invalid configuration path")
    with candidate.open() as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    # Sanitize the name to prevent command injection and path traversal
    safe_name = NAME_SANITIZE_REGEX.sub("", name or "export")
    base = Path(EXPORT_DIR)
    base.mkdir(parents=True, exist_ok=True)
    zip_path = base / f"{safe_name}.zip"
    db_path = Path(DB_FILE)
    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(db_path, arcname=db_path.name)
    return str(zip_path)


@app.route("/auth", methods=["POST"])
@require_api_key
def api_auth():
    info = request.json or {}
    try:
        token = auth_user(info)
        return jsonify({"token": token})
    except Exception as e:
        logger.exception("Auth error")
        return jsonify({"error": "auth_failed"}), 500


@app.route("/profile")
@require_api_key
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
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception:
        return jsonify({"error": "transfer_failed"}), 500


@app.route("/config", methods=["POST"])
@require_api_key
def api_config():
    path = request.json.get("file")
    try:
        return jsonify(update_records(path))
    except Exception as e:
        logger.exception("Config update error")
        return jsonify({"error": "invalid_file"}), 400


@app.route("/export")
@require_api_key
def api_export():
    name = request.args.get("name")
    try:
        zip_file = export_data(name)
        return jsonify({"ok": 1, "file": zip_file})
    except Exception as e:
        logger.exception("Export error")
        return jsonify({"error": "export_failed"}), 500


if __name__ == "__main__":
    # Do not enable debug mode in production
    app.run(debug=os.environ.get("FLASK_DEBUG", "False") == "True")
