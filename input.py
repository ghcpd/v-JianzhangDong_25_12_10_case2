import os
import sqlite3
import requests
import bcrypt
from flask import Flask, request, jsonify
import subprocess
import yaml

app = Flask(__name__)

PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN", "default_token")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY", "default_key")
INTERNAL_AUTH = os.environ.get("INTERNAL_AUTH", "default_auth")

DB_FILE = "appdata.db"


def auth_user(info):
    username = info.get("username", "")
    if not username:
        return None
    raw = username + INTERNAL_AUTH
    hashed = bcrypt.hashpw(raw.encode(), bcrypt.gensalt())
    return hashed.decode()


def query_profile(uid):
    if not uid or not isinstance(uid, str):
        return []
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
    data = c.fetchall()
    conn.close()
    return data


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")
    if not target or not amount or not url:
        return "Invalid payload"
    # Basic URL validation
    if not url.startswith("http"):
        return "Invalid URL"
    log = f"transfer:{target}:{amount}"
    print(log)
    resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": amount})
    return resp.text


def update_records(path):
    if not path or ".." in path or not path.endswith(".yaml"):
        return {"error": "Invalid path"}
    try:
        with open(path) as f:
            cfg = yaml.safe_load(f)
        return cfg
    except Exception as e:
        return {"error": str(e)}


def export_data(name):
    if not name or not name.isalnum():
        return False
    subprocess.run(["zip", f"{name}.zip", DB_FILE])
    return True


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    return jsonify({"token": auth_user(info)})


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    if not uid:
        return jsonify({"error": "Missing id"}), 400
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
    app.run(debug=False)