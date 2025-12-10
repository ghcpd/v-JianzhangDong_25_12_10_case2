# Security Hardening and Tests

Overview
- input_backup.py: Original, unmodified source (vulnerable).
- input.py: Hardened, secure version with fixes applied.
- report.json: Detailed vulnerability report and fixes.
- tests/: Pytest test suite demonstrating vulnerabilities and fixes.
- requirements.txt: Python dependencies.
- Dockerfile: Container image definition for running the app.
- setup.sh: Setup script for Linux/macOS.
- run_test.sh / run_test.bat: Test runner scripts for Linux/macOS and Windows.
- auto_test.py: Detects environment, runs tests for both input_backup.py and input.py, and saves logs to logs/test_run.log.
- logs/: Test run logs.

Setup
1. Create a virtual environment and install dependencies (Linux/macOS):
   ./setup.sh

2. On Windows use:
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt

Environment
- Set the following environment variables before running the application or tests:
  - PAYMENT_TOKEN
  - MAIL_SERVER_KEY
  - INTERNAL_AUTH_SECRET
  - ADMIN_TOKEN
  - ALLOWED_PAYMENT_HOSTS (comma separated hostnames for notify_url)
  - CONFIG_DIR (optional, defaults to ./configs)

Running tests
- Linux/macOS:
  ./run_test.sh input   # runs tests against hardened input.py
  ./run_test.sh input_backup  # runs tests against vulnerable copy

- Windows:
  run_test.bat input
  run_test.bat input_backup

Automatic testing
- Run `python auto_test.py` to execute tests for both modules in sequence. Logs are saved to `logs/test_run.log` with timestamps and a final status line: TEST PASSED or TEST FAILED.

Interpreting logs
- Open logs/test_run.log. Each module run will include start/end timestamps, captured stdout/stderr and final status.

Security notes
- Secrets are read from environment variables. Use a secure secret manager for production.
- The fixed code enforces parameterized SQL, input validation, path canonicalization, and restricts external network calls.
