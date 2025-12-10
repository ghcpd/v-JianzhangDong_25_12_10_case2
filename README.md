# Security Audit and Fix for input.py

Overview
--------
This workspace includes an audited and secured version of `input.py`, a backup of the original vulnerable file (`input_backup.py`), an automated security test (`tests/test_security.py`), and helper scripts to replicate the environment and run tests.

Files generated
---------------
- `input_backup.py` - Original file (unchanged) kept for comparison and tests.
- `input.py` - Secured version with vulnerabilities fixed.
- `report.json` - Structured report describing each vulnerability, severity, fix explanation and code snippets.
- `requirements.txt` - Python dependencies.
- `Dockerfile` - Container recipe to build an image and run tests.
- `setup.sh` - Setup virtual environment and install dependencies (Linux/macOS).
- `run_test.sh` - Runs the security tests on Linux/macOS and writes logs to `logs/test_run.log`.
- `run_test.bat` - Same as above for Windows.
- `auto_test.py` - Auto-detection script: runs the test script for the current environment and writes logs with timestamp.
- `tests/test_security.py` - Tests designed to demonstrate vulnerabilities in `input_backup.py` and that `input.py` defends against them.
- `configs/` - Directory where allowed config files are stored for the fixed implementation.
- `logs/test_run.log` - Test output log (generated when tests run).

Setup
-----
Linux/macOS:
1. Make sure Python 3.8+ is installed.
2. Run `./setup.sh` to create a virtualenv and install dependencies.
3. Activate the environment: `source .venv/bin/activate`.

Windows:
1. Use Python 3.8+.
2. Create a virtualenv and install requirements manually: `python -m venv .venv` then `.venv\Scripts\activate` and `pip install -r requirements.txt`.

Running tests
-------------
Linux/macOS:
- `./run_test.sh` will run the tests and write logs to `logs/test_run.log`. It sets test env vars for safe operation.

Windows:
- `run_test.bat` does the equivalent and writes to `logs\test_run.log`.

Automatic detection and testing
-------------------------------
- `python auto_test.py` will detect the current platform and run the appropriate test script. It logs results (including timestamp and return codes) in `logs/test_run.log` and writes a final summary line: `TEST PASSED` or `TEST FAILED`.

Interpreting logs
-----------------
- The log starts with a timestamped header for each script run, contains the full test output, and ends with `TEST PASSED` or `TEST FAILED`.
- The `tests/test_security.py` script is designed to fail if any assertion showing the security issues is not met. In particular, it demonstrates that `input_backup.py` is vulnerable and that `input.py` defends against the same attacks.

Notes
-----
- Secrets are expected in environment variables in production: `PAYMENT_TOKEN`, `MAIL_SERVER_KEY`, `INTERNAL_AUTH`, `API_KEY`.
- The fixed `input.py` restricts config file loads to the `configs/` directory by design to prevent path traversal.
- API endpoints now require an `X-API-KEY` header for sensitive operations in the fixed version. For tests we use a test key.

If you need additional tests or a more comprehensive allowlist for notify endpoints, I can add them.
