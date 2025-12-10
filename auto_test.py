#!/usr/bin/env python3
import os
import platform
import subprocess
import datetime
from pathlib import Path

LOG_DIR = Path('logs')
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / 'test_run.log'

def run_command(cmd, env=None):
    t0 = datetime.datetime.utcnow().isoformat()
    with LOG_FILE.open('a') as f:
        f.write(f"\n=== START {t0} CMD: {' '.join(cmd)} ===\n")
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
    t1 = datetime.datetime.utcnow().isoformat()
    with LOG_FILE.open('a') as f:
        f.write(res.stdout)
        f.write(f"\n=== END {t1} RETURN: {res.returncode} ===\n")
    return res.returncode

def main():
    system = platform.system()
    py_env = os.environ.copy()
    # Ensure tests use test secrets
    py_env['PAYMENT_TOKEN'] = py_env.get('PAYMENT_TOKEN','test_payment_token')
    py_env['INTERNAL_AUTH'] = py_env.get('INTERNAL_AUTH','test_internal_auth')
    py_env['API_KEY'] = py_env.get('API_KEY','test_api_key')
    py_env['DB_FILE'] = 'appdata.db'

    scripts = []
    if system == 'Windows':
        scripts.append(['cmd','/c','run_test.bat'])
    else:
        scripts.append(['bash','run_test.sh'])

    overall_success = True
    for cmd in scripts:
        rc = run_command(cmd, env=py_env)
        if rc != 0:
            overall_success = False

    final = 'TEST PASSED' if overall_success else 'TEST FAILED'
    with LOG_FILE.open('a') as f:
        f.write(f"\nFINAL STATUS: {final}\n")
    print(final)
    return 0 if overall_success else 2

if __name__ == '__main__':
    raise SystemExit(main())
