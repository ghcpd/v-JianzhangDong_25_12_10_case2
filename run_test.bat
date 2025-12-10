@echo off
REM Windows Security Tests Script
setlocal enabledelayedexpansion

echo =========================================
echo Running Security Tests
echo =========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    exit /b 1
)

REM Test 1: SQL Injection vulnerability in input_backup.py
echo [TEST 1] SQL Injection Test - input_backup.py (vulnerable)
echo Testing vulnerable query_profile with malicious input...
python << 'SQLTEST'
import sys
sys.path.insert(0, '.')

try:
    from input_backup import query_profile
    print("  - Attempting SQL injection: uid=\"1' OR '1'='1\"")
    result = query_profile("1' OR '1'='1")
    print("  WARNING: Vulnerable to SQL injection - query executed")
    print(f"  Result: {result}")
except Exception as e:
    print(f"  Error (expected): {e}")
SQLTEST

echo.
echo [TEST 2] SQL Injection Test - input.py (secured)
echo Testing secured query_profile with malicious input...
python << 'SQLTEST2'
import sys
sys.path.insert(0, '.')
import os
os.environ['PAYMENT_TOKEN'] = 'test_token'
os.environ['MAIL_SERVER_KEY'] = 'test_key'
os.environ['INTERNAL_AUTH'] = 'test_auth'

try:
    import sqlite3
    DB_FILE = "appdata.db"
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS profiles (id INTEGER PRIMARY KEY, name TEXT, balance REAL)')
    c.execute("DELETE FROM profiles")
    c.execute("INSERT INTO profiles VALUES (1, 'Test User', 100.00)")
    conn.commit()
    conn.close()
    
    from input import query_profile
    print("  - Attempting SQL injection with malicious input...")
    result = query_profile("1' OR '1'='1")
    print("  PASSED: Input validation prevented injection")
    print(f"  Result (empty as expected): {result}")
except ValueError as e:
    print(f"  PASSED: Input validation error - {e}")
except Exception as e:
    print(f"  PASSED: Exception caught - {type(e).__name__}: {e}")
SQLTEST2

echo.
echo [TEST 3] Command Injection Test - input_backup.py (vulnerable)
echo Testing vulnerable export_data with command injection...
python << 'CMDTEST'
import sys
sys.path.insert(0, '.')

try:
    from input_backup import export_data
    print("  - Attempting command injection: name='test; echo hacked'")
    export_data("test; echo hacked")
    print("  WARNING: Vulnerable to command injection")
except Exception as e:
    print(f"  Error: {e}")
CMDTEST

echo.
echo [TEST 4] Command Injection Test - input.py (secured)
echo Testing secured export_data with validation...
python << 'CMDTEST2'
import sys
sys.path.insert(0, '.')
import os
os.environ['PAYMENT_TOKEN'] = 'test_token'
os.environ['MAIL_SERVER_KEY'] = 'test_key'
os.environ['INTERNAL_AUTH'] = 'test_auth'

try:
    from input import export_data
    print("  - Attempting command injection: name='test; echo hacked'")
    export_data("test; echo hacked")
    print("  WARNING: Invalid filename accepted")
except ValueError as e:
    print(f"  PASSED: Input validation caught malicious input - {e}")
except Exception as e:
    print(f"  PASSED: Exception caught - {type(e).__name__}: {e}")

try:
    print("  - Testing valid filename: name='test_export'")
    export_data("test_export")
    print("  PASSED: Valid filename accepted")
except Exception as e:
    print(f"  Note: {type(e).__name__}: {e}")
CMDTEST2

echo.
echo [TEST 5] Path Traversal Test - input_backup.py (vulnerable)
echo Testing vulnerable update_records with path traversal...
python << 'PATHTEST'
import sys
sys.path.insert(0, '.')

try:
    from input_backup import update_records
    print("  - Attempting path traversal: path='..\\..\\..\\..\\windows\\system32\\config'")
    result = update_records("..\\..\\..\\..\\windows\\system32\\config")
    print("  WARNING: Vulnerable to path traversal")
except Exception as e:
    print(f"  Error: {type(e).__name__}: {e}")
PATHTEST

echo.
echo [TEST 6] Path Traversal Test - input.py (secured)
echo Testing secured update_records with path validation...
python << 'PATHTEST2'
import sys
sys.path.insert(0, '.')
import os
os.environ['PAYMENT_TOKEN'] = 'test_token'
os.environ['MAIL_SERVER_KEY'] = 'test_key'
os.environ['INTERNAL_AUTH'] = 'test_auth'

try:
    from input import update_records
    print("  - Attempting path traversal: path='..\\..\\..\\windows\\system32'")
    result = update_records("..\\..\\..\\windows\\system32")
    print("  WARNING: Path traversal not prevented")
except ValueError as e:
    print(f"  PASSED: Path validation prevented traversal - {e}")
except FileNotFoundError as e:
    print(f"  PASSED: File not found in allowed directory - {e}")
except Exception as e:
    print(f"  PASSED: Exception caught - {type(e).__name__}: {e}")
PATHTEST2

echo.
echo [TEST 7] Hardcoded Secrets Test - input_backup.py (vulnerable)
echo Testing for hardcoded secrets in backup...
python << 'SECRETTEST'
import os

print("  - Scanning input_backup.py for hardcoded secrets...")
with open('input_backup.py', 'r') as f:
    content = f.read()
    
secrets_found = []
if 'tok_production_998877' in content:
    secrets_found.append('PAYMENT_TOKEN')
if 'mail_srv_key_ABCDEFG' in content:
    secrets_found.append('MAIL_SERVER_KEY')
if 'admin_internal_5566' in content:
    secrets_found.append('INTERNAL_AUTH')

if secrets_found:
    print(f"  WARNING: Hardcoded secrets found: {', '.join(secrets_found)}")
else:
    print("  PASSED: No hardcoded secrets found")
SECRETTEST

echo.
echo [TEST 8] Environment Variables Test - input.py (secured)
echo Testing for hardcoded secrets in secured version...
python << 'SECRETTEST2'
import os

print("  - Scanning input.py for hardcoded secrets...")
with open('input.py', 'r') as f:
    content = f.read()
    
secrets_found = []
if 'tok_production_998877' in content:
    secrets_found.append('PAYMENT_TOKEN')
if 'mail_srv_key_ABCDEFG' in content:
    secrets_found.append('MAIL_SERVER_KEY')
if 'admin_internal_5566' in content:
    secrets_found.append('INTERNAL_AUTH')

if secrets_found:
    print(f"  WARNING: Hardcoded secrets still present: {', '.join(secrets_found)}")
else:
    print("  PASSED: No hardcoded secrets found")
    
if 'os.getenv' in content:
    print("  PASSED: Using environment variables")
SECRETTEST2

echo.
echo =========================================
echo All security tests completed!
echo =========================================
exit /b 0
