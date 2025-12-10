import os
import platform
import subprocess
from datetime import datetime


LOG_DIR = os.path.join("logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "test_run.log")


def ts():
    return datetime.utcnow().isoformat() + "Z"


def run_and_log(command, label):
    start = ts()
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(f"{start} START {label} {' '.join(command)}\n")
        try:
            p = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, shell=False)
            out = p.stdout
            code = p.returncode
            fh.write(out + "\n")
            status = "TEST PASSED" if code == 0 else "TEST FAILED"
            fh.write(f"{ts()} END {label} exit_code={code} {status}\n")
            return code, out
        except Exception as e:
            fh.write(f"{ts()} ERROR {label} {e}\n")
            return 1, str(e)


def main():
    system = platform.system().lower()
    if system == "windows":
        runner = ["run_test.bat"]
    else:
        runner = ["./run_test.sh"]

    tests = ["tests/test_backup_checks.py", "tests/test_fixed_checks.py"]
    overall_success = True
    for t in tests:
        cmd = runner + [t]
        code, out = run_and_log(cmd, t)
        print(f"{t}: exit {code}")
        if code != 0:
            overall_success = False

    final = "TEST PASSED" if overall_success else "TEST FAILED"
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(f"{ts()} FINAL {final}\n")

    if overall_success:
        print("All tests passed")
        return 0
    else:
        print("One or more tests failed")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
