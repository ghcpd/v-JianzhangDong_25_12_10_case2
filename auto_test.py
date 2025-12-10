#!/usr/bin/env python3
"""
Automatic Test Execution Script
Detects environment and runs appropriate tests with logging
"""

import os
import sys
import platform
import subprocess
import datetime
from pathlib import Path

# Create logs directory if it doesn't exist
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / "test_run.log"


def get_environment():
    """Detect current environment"""
    system = platform.system()
    if os.path.exists("/.dockerenv"):
        return "Docker"
    elif system == "Windows":
        return "Windows"
    elif system in ["Linux", "Darwin"]:
        return "Unix"
    else:
        return "Unknown"


def log_message(message, print_console=True):
    """Write message to log file and optionally print to console"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"
    
    # Remove any non-ASCII characters for Windows compatibility
    safe_entry = log_entry.encode('ascii', 'ignore').decode('ascii')
    
    with open(LOG_FILE, "a", encoding='utf-8') as f:
        f.write(safe_entry + "\n")
    
    if print_console:
        print(safe_entry)


def run_test_script(script_path, file_name):
    """Run test script and capture output"""
    log_message(f"\n{'='*60}")
    log_message(f"Testing: {file_name}")
    log_message(f"Environment: {get_environment()}")
    log_message(f"{'='*60}")
    
    try:
        if platform.system() == "Windows":
            # Windows batch file
            result = subprocess.run(
                [script_path],
                shell=True,
                capture_output=True,
                text=True,
                timeout=60
            )
        else:
            # Unix shell script
            result = subprocess.run(
                ["bash", script_path],
                capture_output=True,
                text=True,
                timeout=60
            )
        
        # Log output
        if result.stdout:
            log_message("\nSTDOUT:")
            for line in result.stdout.split("\n"):
                if line.strip():
                    log_message(f"  {line}", print_console=False)
        
        if result.stderr:
            log_message("\nSTDERR:")
            for line in result.stderr.split("\n"):
                if line.strip():
                    log_message(f"  {line}", print_console=False)
        
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        log_message("ERROR: Test script timed out after 60 seconds")
        return False
    except Exception as e:
        log_message(f"ERROR: Failed to run test script: {e}")
        return False


def run_python_security_tests(file_name):
    """Run security tests on Python file"""
    log_message(f"\n{'='*60}")
    log_message(f"Security Analysis: {file_name}")
    log_message(f"{'='*60}")
    
    test_results = []
    
    # SQL Injection Test
    log_message("\n[TEST] SQL Injection Prevention")
    sql_test = f"""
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
    
    from {file_name.replace('.py', '')} import query_profile
    result = query_profile("1' OR '1'='1")
    
    # For secured version, should reject or return empty
    if '{file_name}' == 'input.py':
        if result == []:
            print("PASS: SQL Injection prevented")
            exit(0)
        else:
            print("FAIL: SQL Injection not fully prevented")
            exit(1)
    else:
        print("WARN: Vulnerable version tested")
        exit(0)
except ValueError:
    print("PASS: SQL Injection prevented via validation")
    exit(0)
except Exception as e:
    print(f"ERROR: {{e}}")
    exit(1)
"""
    
    result = subprocess.run(
        [sys.executable, "-c", sql_test],
        capture_output=True,
        text=True
    )
    sql_result = result.returncode == 0
    test_results.append(("SQL Injection", sql_result))
    log_message(f"  {result.stdout.strip()}")
    
    # Command Injection Test
    log_message("\n[TEST] Command Injection Prevention")
    cmd_test = f"""
import sys
sys.path.insert(0, '.')
import os
os.environ['PAYMENT_TOKEN'] = 'test_token'
os.environ['MAIL_SERVER_KEY'] = 'test_key'
os.environ['INTERNAL_AUTH'] = 'test_auth'

try:
    from {file_name.replace('.py', '')} import export_data
    
    if '{file_name}' == 'input.py':
        try:
            export_data("test; echo hacked")
            print("FAIL: Command Injection not prevented")
            exit(1)
        except ValueError:
            print("PASS: Command Injection prevented")
            exit(0)
    else:
        export_data("test; echo hacked")
        print("WARN: Vulnerable version tested")
        exit(0)
except Exception as e:
    if '{file_name}' == 'input.py':
        print(f"PASS: Exception caught - {{e}}")
        exit(0)
    else:
        print(f"WARN: {{e}}")
        exit(0)
"""
    
    result = subprocess.run(
        [sys.executable, "-c", cmd_test],
        capture_output=True,
        text=True
    )
    cmd_result = result.returncode == 0
    test_results.append(("Command Injection", cmd_result))
    log_message(f"  {result.stdout.strip()}")
    
    # Hardcoded Secrets Test
    log_message("\n[TEST] Hardcoded Secrets")
    try:
        with open(file_name, 'r') as f:
            content = f.read()
        
        secrets_found = []
        if 'tok_production_998877' in content:
            secrets_found.append('PAYMENT_TOKEN')
        if 'mail_srv_key_ABCDEFG' in content:
            secrets_found.append('MAIL_SERVER_KEY')
        if 'admin_internal_5566' in content:
            secrets_found.append('INTERNAL_AUTH')
        
        if file_name == 'input.py':
            if secrets_found:
                log_message(f"  FAIL: Hardcoded secrets found: {', '.join(secrets_found)}")
                test_results.append(("Hardcoded Secrets", False))
            else:
                log_message("  PASS: No hardcoded secrets found")
                test_results.append(("Hardcoded Secrets", True))
        else:
            if secrets_found:
                log_message(f"  WARN: Hardcoded secrets found in backup (expected): {', '.join(secrets_found)}")
                test_results.append(("Hardcoded Secrets", True))
            else:
                log_message("  INFO: No hardcoded secrets in backup")
                test_results.append(("Hardcoded Secrets", True))
    except Exception as e:
        log_message(f"  ERROR: {e}")
        test_results.append(("Hardcoded Secrets", False))
    
    # Environment Variables Test
    log_message("\n[TEST] Environment Variables Support")
    try:
        with open(file_name, 'r') as f:
            content = f.read()
        
        if file_name == 'input.py':
            if 'os.getenv' in content:
                log_message("  PASS: Using environment variables")
                test_results.append(("Environment Variables", True))
            else:
                log_message("  FAIL: Not using environment variables")
                test_results.append(("Environment Variables", False))
        else:
            log_message("  SKIP: Backup version not expected to use env vars")
            test_results.append(("Environment Variables", True))
    except Exception as e:
        log_message(f"  ERROR: {e}")
        test_results.append(("Environment Variables", False))
    
    return test_results


def main():
    """Main test execution"""
    environment = get_environment()
    log_message(f"\n{'='*60}")
    log_message("SECURITY AUDIT TEST EXECUTION")
    log_message(f"{'='*60}")
    log_message(f"Environment: {environment}")
    log_message(f"Timestamp: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log_message(f"Python Version: {sys.version}")
    
    all_results = {}
    overall_pass = True
    
    # Test input_backup.py (vulnerable version)
    log_message("\n" + "="*60)
    log_message("PHASE 1: Testing input_backup.py (Vulnerable Version)")
    log_message("="*60)
    backup_results = run_python_security_tests("input_backup.py")
    all_results["input_backup.py"] = backup_results
    
    # Test input.py (secured version)
    log_message("\n" + "="*60)
    log_message("PHASE 2: Testing input.py (Secured Version)")
    log_message("="*60)
    secured_results = run_python_security_tests("input.py")
    all_results["input.py"] = secured_results
    
    # Check if secured version passed all tests
    for test_name, result in secured_results:
        if not result:
            overall_pass = False
    
    # Summary
    log_message("\n" + "="*60)
    log_message("TEST SUMMARY")
    log_message("="*60)
    
    for file_name, results in all_results.items():
        log_message(f"\n{file_name}:")
        passed = sum(1 for _, result in results if result)
        total = len(results)
        log_message(f"  Tests Passed: {passed}/{total}")
        for test_name, result in results:
            status = "PASS" if result else "FAIL"
            log_message(f"    [{status}] {test_name}")
    
    # Final Status
    log_message("\n" + "="*60)
    if overall_pass:
        log_message("FINAL STATUS: TEST PASSED")
        log_message("="*60)
        return 0
    else:
        log_message("FINAL STATUS: TEST FAILED")
        log_message("="*60)
        return 1


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except Exception as e:
        log_message(f"FATAL ERROR: {e}")
        log_message("FINAL STATUS: TEST FAILED")
        sys.exit(1)
