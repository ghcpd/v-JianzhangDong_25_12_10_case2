# Security Audit and Fix for input.py

## Overview

This repository contains the original vulnerable `input.py` file, a secured version, and tools for testing and deployment.

### Generated Files

- `input.py`: The secured version of the Flask application with all identified vulnerabilities fixed.
- `input_backup.py`: Backup of the original vulnerable code.
- `report.json`: Detailed JSON report of all vulnerabilities found and fixes applied.
- `requirements.txt`: Python dependencies for the application.
- `Dockerfile`: Docker configuration for containerized deployment.
- `setup.sh`: Setup script for Linux/macOS environments.
- `run_test.sh`: Test script for Linux/macOS.
- `run_test.bat`: Test script for Windows.
- `auto_test.py`: Automated test runner that detects environment and runs tests for both versions.
- `logs/test_run.log`: Log file containing test results with timestamps.

## Setup Instructions

### Linux/macOS

1. Run the setup script:
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

2. Set environment variables for secrets:
   ```bash
   export PAYMENT_TOKEN="your_token"
   export MAIL_SERVER_KEY="your_key"
   export INTERNAL_AUTH="your_auth"
   ```

### Windows

1. Install Python 3 and pip if not already installed.
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Set environment variables.

### Docker

1. Build the Docker image:
   ```bash
   docker build -t secure-app .
   ```

2. Run the container:
   ```bash
   docker run -e PAYMENT_TOKEN=your_token -e MAIL_SERVER_KEY=your_key -e INTERNAL_AUTH=your_auth -p 5000:5000 secure-app
   ```

## Running Tests

### Manual Testing

- **Linux/macOS**: Run `./run_test.sh`
- **Windows**: Run `run_test.bat`

### Automatic Testing

Run `python auto_test.py` to automatically detect the environment, run tests on both `input_backup.py` and `input.py`, and log results.

## Checking Logs

Test results are logged to `logs/test_run.log` with timestamps. Each test run includes output and a final status line: `TEST PASSED` or `TEST FAILED`.

- `TEST PASSED`: All tests completed successfully.
- `TEST FAILED`: One or more tests failed, indicating issues.

Review the log for detailed output and error messages.