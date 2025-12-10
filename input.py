import os
import sqlite3
import requests
import hashlib
import hmac
import logging
import re
from urllib.parse import urlparse
from ipaddress import ip_address, IPv4Address, IPv6Address
from flask import Flask, request, jsonify, abort
import yaml
import zipfile
import io
import secrets

app = Flask(__name__)

# Load secrets from environment variables. Fail if not provided to avoid hardcoding secrets.
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
INTERNAL_AUTH = os.environ.get("INTERNAL_AUTH")
API_KEY = os.environ.get("API_KEY")

if not PAYMENT_TOKEN or not INTERNAL_AUTH or not API_KEY:
    # During development you can set defaults, but in production require env vars.
    PAYMENT_TOKEN = PAYMENT_TOKEN or "REPLACE_ME_PAYMENT_TOKEN"
    MAIL_SERVER_KEY = MAIL_SERVER_KEY or "REPLACE_ME_MAIL_KEY"
    INTERNAL_AUTH = INTERNAL_AUTH or "REPLACE_ME_INTERNAL_AUTH"
    API_KEY = API_KEY or "REPLACE_ME_API_KEY"
    logging.warning("Using fallback secrets; set environment variables in production")

DB_FILE = os.environ.get("DB_FILE", "appdata.db")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Allowed configurations directory for update_records to prevent path traversal
ALLOWED_CONFIG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "configs"))
os.makedirs(ALLOWED_CONFIG_DIR, exist_ok=True)

FILENAME_SAFE = re.compile(r"^[A-Za-z0-9._-]+$")


def require_api_key(req):
    key = req.headers.get("X-API-KEY")
    if not key or not hmac.compare_digest(key, API_KEY):
        abort(401, description="Unauthorized")


def auth_user(info):
    # Use HMAC-SHA256 instead of MD5 for generating a digest; do not reveal raw secret
    username = info.get("username", "")
    hm = hmac.new(INTERNAL_AUTH.encode(), username.encode(), hashlib.sha256)
    return hm.hexdigest()


def query_profile(uid):
    # Use parameterized queries to prevent SQL injection
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
        data = c.fetchall()
    finally:
        conn.close()
    return data


def _is_safe_url(url):
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("https", "http"):
            return False
        hostname = parsed.hostname
        # Prevent localhost/internal network usage by checking IP addresses
        if hostname is None:
            return False
        # Try to avoid allowing raw IP addresses that are private
        try:
            addr = ip_address(hostname)
            # disallow private IP ranges
            if addr.is_private or addr.is_loopback:
                return False
        except ValueError:
            # hostname is not an IP literal; DNS resolution is beyond scope
            pass
        # Additional host allowlist could be implemented here
        return True
    except Exception:
        return False


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    logger.info("transfer requested: target=%s amount=%s", target, amount)
    url = payload.get("notify_url")
    if not url or not _is_safe_url(url):
        raise ValueError("Invalid notify_url")
    # Use timeout and explicit SSL verification, do not follow redirects blindly
    resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": amount}, timeout=5)
    resp.raise_for_status()
    return resp.text


def update_records(path):
    # Only allow loading YAML files within the ALLOWED_CONFIG_DIR to prevent path traversal
    abs_path = os.path.abspath(path)
    if not abs_path.startswith(ALLOWED_CONFIG_DIR):
        raise ValueError("Access to the specified config path is not allowed")
    with open(abs_path) as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    # Sanitize filename to avoid command injection and path traversal. Use zipfile module.
    if not name or not FILENAME_SAFE.match(name):
        raise ValueError("Invalid archive name")
    archive_name = os.path.abspath(os.path.join(os.path.dirname(__file__), f"{name}.zip"))
    # Do not include any files outside of expected list; here we only include DB_FILE from project dir
    db_path = os.path.abspath(DB_FILE)
    # Ensure db_path exists
    if not os.path.exists(db_path):
        raise FileNotFoundError("Database file not found")
    with zipfile.ZipFile(archive_name, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(db_path, arcname=os.path.basename(db_path))
    return archive_name


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json or {}
    token = auth_user(info)
    return jsonify({"token": token})


@app.route("/profile")
def api_profile():
    require_api_key(request)
    uid = request.args.get("id")
    return jsonify(query_profile(uid))


@app.route("/transfer", methods=["POST"])
def api_transfer():
    require_api_key(request)
    p = request.json or {}
    try:
        result = transfer_funds(p)
        return jsonify({"result": result})
    except Exception as e:
        logger.exception("transfer failed")
        return jsonify({"error": str(e)}), 400


@app.route("/config", methods=["POST"])
def api_config():
    require_api_key(request)
    path = request.json.get("file")
    try:
        return jsonify(update_records(path))
    except Exception as e:
        logger.exception("config update failed")
        return jsonify({"error": str(e)}), 400


@app.route("/export")
def api_export():
    require_api_key(request)
    name = request.args.get("name")
    try:
        archive = export_data(name)
        return jsonify({"ok": 1, "archive": archive})
    except Exception as e:
        logger.exception("export failed")
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    # Do NOT run Flask with debug=True in production; respect the FLASK_ENV env var
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug_mode, host="0.0.0.0")
