# Security Audit and Fixes for input.py

This repository contains an audited and secured version of the provided `input.py`, plus tests and helper scripts to reproduce and validate the fixes.

Files added/generated:

- `input_backup.py` — Original (unmodified) copy of the provided `input.py` for comparison and testing.
- `input.py` — Fixed and hardened application source.
- `report.json` — Structured JSON report detailing discovered vulnerabilities, severity and fixes.
- `tests/` — pytest tests asserting the presence of vulnerabilities in `input_backup.py` and that `input.py` is fixed.
- `run_test.sh` — Runs pytest on Linux/macOS. Accepts an optional test path argument.
- `run_test.bat` — Runs pytest on Windows. Accepts an optional test path argument.
- `auto_test.py` — Automatically detects environment (Windows/Linux) and runs tests for `input_backup.py` and `input.py` in sequence. Logs to `logs/test_run.log` including timestamps and final pass/fail status.
- `requirements.txt` — Python dependencies.
- `Dockerfile` — Minimal image that runs `auto_test.py`.
- `setup.sh` — Helper to create a Python virtualenv and install requirements on Linux/macOS.

Overview / purpose
- `input_backup.py` preserves the original file so tests can demonstrate the exact issues.
- `input.py` removes hardcoded secrets, replaces MD5 with HMAC-SHA256, uses parameterized SQL, validates notify URLs and signs notifications instead of sending secrets, prevents path traversal for configuration loading, creates zips using Python APIs (no shell), disables debug by default, logs safely, and enforces API key checks on sensitive endpoints.

Usage

1) Install dependencies (Linux/macOS):

```bash
./setup.sh
```

2) Run tests manually (Linux/macOS):

```bash
./run_test.sh
```

3) Run tests manually (Windows):

```powershell
.\run_test.bat
```

4) Run automatic tests (auto_test.py):

```bash
python auto_test.py
```

Logs
- All test runs by `auto_test.py` are saved to `logs/test_run.log`. Each test run contains timestamps, the command invoked, the test output, and a final `TEST PASSED` or `TEST FAILED` line.

Notes
- Before deploying, set required environment variables for secrets and configuration (for example: `ADMIN_API_KEY`, `PAYMENT_TOKEN`, `INTERNAL_AUTH_KEY`, `NOTIFY_SECRET`).
- The fix attempts to be conservative — remove unsafe constructs and require environment-provided secrets rather than hardcoding or leaking them.
