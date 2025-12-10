import os
import platform
import subprocess
import datetime

LOG_DIR = os.path.join('logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

MODULES = ['input_backup', 'input']

def run_command(cmd, env=None):
    start = datetime.datetime.utcnow().isoformat() + 'Z'
    out = ''
    try:
        proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env)
        out = proc.stdout + '\n' + proc.stderr
        status = 'PASSED' if proc.returncode == 0 else 'FAILED'
    except Exception as e:
        out = str(e)
        status = 'FAILED'
    end = datetime.datetime.utcnow().isoformat() + 'Z'
    return start, end, status, out


def main():
    system = platform.system()
    with open(LOG_FILE, 'a') as fh:
        fh.write('AUTO-TEST RUN: ' + datetime.datetime.utcnow().isoformat() + 'Z\n')
        all_passed = True
        for mod in MODULES:
            fh.write(f"\n--- Testing module: {mod} ---\n")
            env = os.environ.copy()
            env['TARGET_MODULE'] = mod
            if system == 'Windows':
                cmd = f"run_test.bat {mod}"
            else:
                cmd = f"bash run_test.sh {mod}"
            start, end, status, out = run_command(cmd, env=env)
            fh.write(f"Start: {start}\nEnd: {end}\nStatus: {status}\n")
            fh.write("Output:\n")
            fh.write(out + '\n')
            if status != 'PASSED':
                all_passed = False
        final = 'TEST PASSED' if all_passed else 'TEST FAILED'
        fh.write('\nFINAL STATUS: ' + final + '\n')
    print(final)
    return 0 if all_passed else 1

if __name__ == '__main__':
    raise SystemExit(main())
