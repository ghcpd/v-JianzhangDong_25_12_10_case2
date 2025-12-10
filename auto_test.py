import os
import subprocess
import sys
import datetime

LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')


def timestamp():
    return datetime.datetime.utcnow().isoformat() + 'Z'


def run_command(cmd, capture=True):
    try:
        completed = subprocess.run(cmd, shell=True, check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return completed.returncode, completed.stdout
    except Exception as e:
        return 2, str(e)


def log(msg):
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(msg + '\n')


def run_check_for(file, expect):
    cmd = f"python run_checks.py {file} --expect={expect}"
    log(f"[{timestamp()}] RUNNING: {cmd}")
    rc, out = run_command(cmd)
    log(f"[{timestamp()}] OUTPUT for {file}:\n{out}")
    status = 'TEST PASSED' if rc == 0 else 'TEST FAILED'
    log(f"[{timestamp()}] RESULT for {file}: {status} (rc={rc})")
    return rc == 0


def run_platform_script():
    system = sys.platform
    if system.startswith('win'):
        script = 'run_test.bat'
    else:
        script = './run_test.sh'
    log(f"[{timestamp()}] Running platform script: {script}")
    rc, out = run_command(script)
    log(f"[{timestamp()}] Platform script output:\n{out}")
    log(f"[{timestamp()}] Platform script exit code: {rc}")
    return rc == 0


if __name__ == '__main__':
    # Start fresh log
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Auto test run at {timestamp()}\n")

    overall = True
    # Run checks: backup (expect vulnerable)
    ok_backup = run_check_for('input_backup.py', 'vulnerable')
    # Run checks: fixed (expect secure)
    ok_fixed = run_check_for('input.py', 'secure')

    # Also run the platform script for completeness
    platform_ok = run_platform_script()

    overall = ok_backup and ok_fixed and platform_ok

    final_status = 'TEST PASSED' if overall else 'TEST FAILED'
    log(f"[{timestamp()}] Final status: {final_status}")
    print(final_status)
    sys.exit(0 if overall else 1)
