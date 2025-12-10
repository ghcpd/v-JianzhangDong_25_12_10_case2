import os
import sys
import shutil
import subprocess
import platform
from datetime import datetime
import time
import requests
import sqlite3

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "test_run.log")

os.makedirs(LOG_DIR, exist_ok=True)

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {message}\n")
        f.flush()

def detect_environment():
    system = platform.system()
    if system == "Windows":
        return "windows"
    elif system in ["Linux", "Darwin"]:
        return "linux"
    else:
        return "unknown"

def test_security(file_to_test):
    log(f"Running security tests for {file_to_test}")
    success = True

    # Test SQL Injection
    try:
        response = requests.get('http://127.0.0.1:5000/profile?id=999%27%20OR%201=1%20--', timeout=5)
        log(f"Response status: {response.status_code}")
        log(f"Response text start: {response.text[:100]}")
        if response.status_code == 200:
            data = response.json()
            log(f"Data: {data}")
            if isinstance(data, list) and len(data) > 0:  # Should return no data for secure version
                log(f"SQL Injection vulnerability detected in {file_to_test}")
                success = False
            else:
                log(f"SQL Injection test passed for {file_to_test}")
        else:
            log(f"Profile endpoint failed for {file_to_test}")
            success = False
    except Exception as e:
        log(f"SQL Injection test error for {file_to_test}: {str(e)}")
        success = False

    # Test Path Traversal
    try:
        response = requests.post('http://127.0.0.1:5000/config', json={"file": "../../../etc/passwd"}, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if "error" not in data:  # If no error, vulnerable
                log(f"Path Traversal vulnerability detected in {file_to_test}")
                success = False
            else:
                log(f"Path Traversal test passed for {file_to_test}")
        else:
            log(f"Config endpoint failed for {file_to_test}")
            success = False
    except Exception as e:
        log(f"Path Traversal test error for {file_to_test}: {str(e)}")
        success = False

    return success

def run_test(file_to_test):
    if file_to_test == "input.py":
        # Test current input.py
        test_file = "input.py"
        # Set env vars for input.py
        os.environ["PAYMENT_TOKEN"] = "secure_token"
        os.environ["MAIL_SERVER_KEY"] = "secure_key"
        os.environ["INTERNAL_AUTH"] = "secure_auth"
    else:
        # Backup current input.py
        if os.path.exists("input.py"):
            shutil.move("input.py", "input_temp.py")
        # Copy the file to test as input.py
        shutil.copy(file_to_test, "input.py")
        test_file = "input.py"

    proc = None
    try:
        # Setup database
        if os.path.exists("appdata.db"):
            os.remove("appdata.db")
        conn = sqlite3.connect("appdata.db")
        c = conn.cursor()
        c.execute("CREATE TABLE profiles (id TEXT, name TEXT, balance REAL)")
        c.execute("INSERT INTO profiles VALUES (1, 'test', 100.0)")
        conn.commit()
        conn.close()

        log(f"Testing {file_to_test}")
        # Start the app
        proc = subprocess.Popen(["python", test_file], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(5)  # Wait for app to start

        if proc.poll() is None:  # Still running
            log("App started successfully")
            # Run security tests
            security_passed = test_security(file_to_test)
            if security_passed:
                status = "TEST PASSED"
            else:
                status = "TEST FAILED"
        else:
            log("App failed to start")
            status = "TEST FAILED"
        log(f"Status for {file_to_test}: {status}")
        return status == "TEST PASSED"
    except Exception as e:
        log(f"Exception during test: {str(e)}")
        return False
    finally:
        if proc:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except:
                proc.kill()
        if file_to_test != "input.py":
            # Restore
            if os.path.exists("input.py"):
                os.remove("input.py")
            if os.path.exists("input_temp.py"):
                shutil.move("input_temp.py", "input.py")

if __name__ == "__main__":
    log("Starting auto test")
    files_to_test = ["input_backup.py", "input.py"]
    overall_success = True
    for file in files_to_test:
        if os.path.exists(file):
            success = run_test(file)
            if not success:
                overall_success = False
        else:
            log(f"File {file} not found")
            overall_success = False
    final_status = "TEST PASSED" if overall_success else "TEST FAILED"
    log(f"Overall: {final_status}")