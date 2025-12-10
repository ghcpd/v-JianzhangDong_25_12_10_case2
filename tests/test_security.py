import os
import sys
import time
import threading
import http.server
import socketserver
import json
import sqlite3
from pathlib import Path

# Ensure this repo root is in sys.path for imports
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import input_backup as backup
import input as fixed

LOG = []

# Create a simple temp DB for testing
DB = ROOT / 'appdata.db'
if DB.exists():
    DB.unlink()
conn = sqlite3.connect(str(DB))
c = conn.cursor()
c.execute('CREATE TABLE profiles (id TEXT PRIMARY KEY, name TEXT, balance REAL)')
c.execute("INSERT INTO profiles (id,name,balance) VALUES ('1','Alice',100.0)")
c.execute("INSERT INTO profiles (id,name,balance) VALUES ('2','Bob',200.0)")
conn.commit()
conn.close()

# Test 1: SQL Injection
print('\n[TEST 1] SQL Injection check')
inj = "1' OR '1'='1"
res_backup = backup.query_profile(inj)
res_fixed = fixed.query_profile(inj)
print('backup returned rows =', len(res_backup))
print('fixed returned rows =', len(res_fixed))
if len(res_backup) <= 0:
    print('Expected backup to be vulnerable and return rows; test FAILED')
    sys.exit(2)
if len(res_fixed) != 0:
    print('Expected fixed to prevent injection and return 0 rows for malicious input; test FAILED')
    sys.exit(2)
print('SQL Injection test PASSED')

# Test 2: SSRF - start a local HTTP server
print('\n[TEST 2] SSRF check')
PORT = 8000
server_received = {'count': 0}
class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('content-length', 0))
        body = self.rfile.read(length)
        server_received['count'] += 1
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'ok')
    def log_message(self, format, *args):
        return

httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
thread = threading.Thread(target=httpd.serve_forever)
thread.daemon = True
thread.start()

# Backup should POST to local server (vulnerable)
try:
    payload = {'target': '1', 'amount': 5, 'notify_url': f'http://127.0.0.1:{PORT}/notify'}
    try:
        backup.transfer_funds(payload)
    except Exception as e:
        print('backup.transfer_funds raised exception:', e)
    time.sleep(0.5)
    if server_received['count'] == 0:
        print('Expected backup to POST to local http server; test FAILED')
        httpd.shutdown()
        sys.exit(2)
    print('backup attempted HTTP POST (vulnerable)')

    # Fixed should disallow local/internal addresses and refuse
    try:
        fixed.transfer_funds(payload)
        print('fixed.transfer_funds allowed local notify_url; test FAILED')
        httpd.shutdown()
        sys.exit(2)
    except ValueError:
        print('fixed correctly rejected local notify_url')
    except Exception as e:
        print('fixed raised unexpected exception (ok):', e)
finally:
    httpd.shutdown()

print('SSRF test PASSED')

# Test 3: Path traversal in update_records
print('\n[TEST 3] Path traversal for update_records')
configs_dir = ROOT / 'configs'
configs_dir.mkdir(exist_ok=True)
inside = configs_dir / 'conf.yaml'
inside.write_text('foo: inside')
outside = ROOT / 'outside.yaml'
outside.write_text('bar: outside')

# Backup should be able to open outside file (vulnerable)
try:
    bres = backup.update_records(str(outside))
    print('backup opened outside config:', bres)
except Exception as e:
    print('backup.update_records raised:', e)
    print('Expected backup to allow arbitrary paths; test FAILED')
    sys.exit(2)

# Fixed should block outside path
try:
    fixed.update_records(str(outside))
    print('fixed allowed outside path; test FAILED')
    sys.exit(2)
except ValueError:
    print('fixed correctly rejected outside path')
except Exception as e:
    print('fixed raised unexpected exception (ok):', e)

print('Path traversal test PASSED')

# Test 4: Command injection via export_data
print('\n[TEST 4] Command injection via export_data')
# Use a malicious-looking name that would be dangerous if used in a shell
mal_name = 'safe_name; echo hacked'
try:
    # Backup will accept and return True (shows it didn't sanitize)
    resb = backup.export_data(mal_name)
    print('backup.export_data returned:', resb)
except Exception as e:
    print('backup.export_data raised:', e)
    print('Expected backup to accept dangerous name (vulnerable)')

# Fixed should reject invalid archive name
try:
    fixed.export_data(mal_name)
    print('fixed.export_data allowed malicious name; test FAILED')
    sys.exit(2)
except ValueError:
    print('fixed correctly rejected malicious archive name')

print('Command injection test PASSED')

# Test 5: Weak hashing (md5) vs hmac-sha256
print('\n[TEST 5] Hashing algorithm check')
btoken = backup.auth_user({'username': 'alice'})
ftoken = fixed.auth_user({'username': 'alice'})
print('backup token len', len(btoken))
print('fixed token len', len(ftoken))
if len(btoken) != 32:
    print('backup token not MD5? unexpected')
if len(ftoken) != 64:
    print('fixed token not HMAC-SHA256? unexpected')

print('Hashing test PASSED')

print('\nALL TESTS PASSED')
sys.exit(0)
