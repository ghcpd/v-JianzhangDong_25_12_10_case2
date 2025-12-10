# Security Audit and Fix Report

## Overview

This project contains a comprehensive security audit and remediation of a Flask application with multiple critical vulnerabilities. The original insecure code (`input_backup.py`) has been analyzed, documented, and fixed (`input.py`).

### Generated Files and Their Purpose

| File | Purpose |
|------|---------|
| **input_backup.py** | Original vulnerable code for comparison and testing |
| **input.py** | Secured version with all vulnerabilities fixed |
| **report.json** | Detailed vulnerability analysis with severity levels |
| **requirements.txt** | Python dependencies for the application |
| **Dockerfile** | Container image for reproducible environment |
| **setup.sh** | Linux/macOS environment setup script |
| **run_test.sh** | Linux/macOS test execution script |
| **run_test.bat** | Windows test execution script |
| **auto_test.py** | Automatic environment detection and test runner |
| **README.md** | This documentation file |
| **logs/test_run.log** | Test execution logs (auto-generated) |

---

## Vulnerabilities Summary

**Total Vulnerabilities Found: 6**
- **Critical**: 3 (SQL Injection, Hardcoded Secrets, Command Injection)
- **High**: 2 (Path Traversal, Insecure Deserialization)
- **Medium**: 1 (Debug Mode Enabled)

### Detailed Vulnerability Report

See `report.json` for the complete vulnerability analysis with:
- Vulnerability type and severity classification
- Affected line numbers
- Detailed descriptions
- Secure code replacements
- Fix explanations

---

## Quick Start

### Option 1: Linux/macOS Setup

#### Prerequisites
- Python 3.8 or higher
- Bash shell
- zip utility (for export functionality)

#### Setup Steps

1. **Clone or download the project**
   ```bash
   cd /path/to/project
   ```

2. **Run the setup script**
   ```bash
   bash setup.sh
   ```
   This will:
   - Create a Python virtual environment
   - Install all dependencies
   - Initialize the SQLite test database
   - Create a `.env` file for secrets management

3. **Activate the virtual environment**
   ```bash
   source venv/bin/activate
   ```

4. **Run the tests**
   ```bash
   bash run_test.sh
   ```

### Option 2: Windows Setup

#### Prerequisites
- Python 3.8 or higher
- PowerShell or Command Prompt
- 7-Zip or equivalent for zip functionality

#### Setup Steps

1. **Open Command Prompt or PowerShell**

2. **Navigate to the project directory**
   ```cmd
   cd path\to\project
   ```

3. **Create and activate virtual environment**
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```

4. **Install dependencies**
   ```cmd
   pip install -r requirements.txt
   ```

5. **Create logs directory**
   ```cmd
   mkdir logs
   mkdir config
   ```

6. **Create .env file with your secrets**
   ```cmd
   notepad .env
   ```
   Add the following content and fill in your actual values:
   ```
   FLASK_APP=input.py
   FLASK_DEBUG=False
   PAYMENT_TOKEN=your_token_here
   MAIL_SERVER_KEY=your_key_here
   INTERNAL_AUTH=your_auth_here
   ```

7. **Run tests**
   ```cmd
   run_test.bat
   ```

### Option 3: Docker Setup

#### Prerequisites
- Docker installed and running

#### Setup Steps

1. **Build the Docker image**
   ```bash
   docker build -t flask-security-audit .
   ```

2. **Run tests in Docker**
   ```bash
   docker run -v $(pwd)/logs:/app/logs flask-security-audit python auto_test.py
   ```

3. **Run the Flask application**
   ```bash
   docker run -p 5000:5000 -e FLASK_DEBUG=false flask-security-audit python -m flask run --host=0.0.0.0
   ```

---

## Running Tests

### Automatic Test Execution (Recommended)

The `auto_test.py` script automatically detects your environment and runs comprehensive security tests:

```bash
python auto_test.py
```

**Features:**
- ✓ Automatic environment detection (Windows/Linux/macOS/Docker)
- ✓ Tests both vulnerable and secured versions
- ✓ Detailed logging with timestamps
- ✓ Timestamped output to `logs/test_run.log`
- ✓ Final status: `TEST PASSED` or `TEST FAILED`

**Sample Output:**
```
[2024-12-10 10:30:45] SECURITY AUDIT TEST EXECUTION
[2024-12-10 10:30:45] ============================================================
[2024-12-10 10:30:45] Environment: Windows
[2024-12-10 10:30:45] PHASE 1: Testing input_backup.py (Vulnerable Version)
[2024-12-10 10:30:46] PASS: SQL Injection detected (expected for vulnerable version)
[2024-12-10 10:30:46] PHASE 2: Testing input.py (Secured Version)
[2024-12-10 10:30:46] PASS: SQL Injection prevented
[2024-12-10 10:30:46] FINAL STATUS: TEST PASSED
```

### Platform-Specific Test Scripts

#### Linux/macOS
```bash
bash run_test.sh
```

Runs comprehensive security tests including:
- SQL Injection tests
- Command Injection tests
- Path Traversal tests
- Hardcoded Secrets scanning
- Environment variable validation

#### Windows
```cmd
run_test.bat
```

Same tests as `run_test.sh`, compatible with Windows environments.

---

## Checking Test Logs

### View Recent Logs
```bash
# Linux/macOS
tail -f logs/test_run.log

# Windows (PowerShell)
Get-Content logs/test_run.log -Tail 20 -Wait
```

### Interpreting Log Output

**Test Log Structure:**
```
[TIMESTAMP] [TEST NAME] [RESULT]
```

**Status Indicators:**
- `✓ PASS` - Test passed, vulnerability is fixed
- `✗ FAIL` - Test failed, vulnerability may remain
- `⚠️ WARNING` - Security concern detected
- `INFO` - Informational message

**Final Status Line:**
```
[TIMESTAMP] FINAL STATUS: TEST PASSED   # All security checks passed
[TIMESTAMP] FINAL STATUS: TEST FAILED   # At least one security check failed
```

---

## Security Fixes Applied

### 1. SQL Injection (Critical)
**Location:** `query_profile()` function, line 23

**Vulnerability:** Dynamic SQL query construction with string formatting
```python
# VULNERABLE
q = "SELECT id,name,balance FROM profiles WHERE id = '%s'" % uid
```

**Fix:** Parameterized queries with input validation
```python
# SECURED
try:
    uid_int = int(uid)
except (ValueError, TypeError):
    return []
q = "SELECT id,name,balance FROM profiles WHERE id = ?"
c.execute(q, (uid_int,))
```

### 2. Hardcoded Secrets (Critical)
**Location:** Lines 11-13

**Vulnerability:** API credentials hardcoded in source
```python
# VULNERABLE
PAYMENT_TOKEN = "tok_production_998877"
MAIL_SERVER_KEY = "mail_srv_key_ABCDEFG"
INTERNAL_AUTH = "admin_internal_5566"
```

**Fix:** Environment-based secret management
```python
# SECURED
from dotenv import load_dotenv
load_dotenv()
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN", "")
MAIL_SERVER_KEY = os.getenv("MAIL_SERVER_KEY", "")
INTERNAL_AUTH = os.getenv("INTERNAL_AUTH", "")
```

### 3. Command Injection (Critical)
**Location:** `export_data()` function, line 35

**Vulnerability:** Unsanitized user input in shell command
```python
# VULNERABLE
cmd = f"zip {name}.zip {DB_FILE}"
subprocess.Popen(cmd, shell=True)
```

**Fix:** Input validation and shell argument escaping
```python
# SECURED
if not all(c.isalnum() or c == '_' for c in name):
    raise ValueError("Invalid filename")
safe_name = shlex.quote(name)
cmd = f"zip {safe_name}.zip {shlex.quote(DB_FILE)}"
```

### 4. Path Traversal (High)
**Location:** `update_records()` function, line 30

**Vulnerability:** Arbitrary file path access
```python
# VULNERABLE
def update_records(path):
    with open(path) as f:
        cfg = yaml.safe_load(f)
```

**Fix:** Path validation and directory confinement
```python
# SECURED
ALLOWED_CONFIG_DIR = Path("config")
config_path = Path(path).resolve()
allowed_path = ALLOWED_CONFIG_DIR.resolve()
if not str(config_path).startswith(str(allowed_path)):
    raise ValueError("Path traversal attempt detected")
```

### 5. Insecure Deserialization (High)
**Location:** `update_records()` function, line 29

**Vulnerability:** YAML deserialization of untrusted files

**Fix:** Combined with path traversal fix; validates file location before deserialization

### 6. Debug Mode in Production (Medium)
**Location:** Flask initialization, line 47

**Vulnerability:** Debugging enabled exposing sensitive information
```python
# VULNERABLE
app.run(debug=True)
```

**Fix:** Environment-controlled debug mode
```python
# SECURED
debug_mode = os.getenv("FLASK_DEBUG", "False").lower() == "true"
app.run(debug=debug_mode)
```

---

## Environment Configuration

### .env File Template

Create a `.env` file in the project root:

```bash
# Flask Configuration
FLASK_APP=input.py
FLASK_DEBUG=False

# API Secrets (Use strong, generated values in production)
PAYMENT_TOKEN=your_production_payment_token_here
MAIL_SERVER_KEY=your_mail_server_key_here
INTERNAL_AUTH=your_internal_auth_token_here
```

**Security Best Practices:**
1. Never commit `.env` to version control
2. Use strong, randomly generated values
3. Rotate secrets regularly
4. Use different secrets for each environment (dev, staging, prod)
5. Restrict file permissions: `chmod 600 .env`

---

## Running the Flask Application

### Development Mode (Local)

```bash
# Activate virtual environment
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows

# Set environment variables
export FLASK_APP=input.py
export FLASK_DEBUG=False

# Run the application
python -m flask run
```

### Production Mode

```bash
export FLASK_DEBUG=False
gunicorn -w 4 -b 0.0.0.0:5000 input:app
```

### Docker Mode

```bash
docker run -p 5000:5000 \
  -e PAYMENT_TOKEN="your_token" \
  -e MAIL_SERVER_KEY="your_key" \
  -e INTERNAL_AUTH="your_auth" \
  flask-security-audit
```

---

## API Endpoints (Secured)

### 1. Authentication
**Endpoint:** `POST /auth`

**Request:**
```json
{
  "username": "user123"
}
```

**Response:**
```json
{
  "token": "hashed_token"
}
```

**Security:** Token is hashed with environment-based secret

### 2. Profile Query
**Endpoint:** `GET /profile?id=1`

**Response:**
```json
[
  [1, "User Name", 1000.0]
]
```

**Security:** SQL injection protected with parameterized queries

### 3. Transfer Funds
**Endpoint:** `POST /transfer`

**Request:**
```json
{
  "target": "user456",
  "amount": 100.0,
  "notify_url": "https://api.example.com/notify"
}
```

**Response:**
```json
{
  "result": "success"
}
```

**Security:** Uses environment-based payment token

### 4. Configuration Update
**Endpoint:** `POST /config`

**Request:**
```json
{
  "file": "config/settings.yaml"
}
```

**Response:**
```json
{
  "config": {...}
}
```

**Security:** Path traversal protected; only allows `config/` directory

### 5. Data Export
**Endpoint:** `GET /export?name=backup`

**Response:**
```json
{
  "ok": 1
}
```

**Security:** Filename validated; only alphanumeric and underscore allowed

---

## Troubleshooting

### Issue: "Python not found"
**Solution:**
```bash
# Check Python installation
python --version
# or
python3 --version

# If not found, install Python 3.8+
```

### Issue: "Module not found: flask"
**Solution:**
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### Issue: "Permission denied" on Linux/macOS
**Solution:**
```bash
# Make scripts executable
chmod +x setup.sh run_test.sh auto_test.py
```

### Issue: ".env file not found"
**Solution:**
```bash
# Create .env file manually
cp .env.example .env
# Edit with your actual secrets
nano .env
```

### Issue: "Database locked" error
**Solution:**
```bash
# Remove old database and reinitialize
rm appdata.db
bash setup.sh  # or python setup script
```

### Issue: "Port 5000 already in use"
**Solution:**
```bash
# Use different port
FLASK_RUN_PORT=5001 python -m flask run

# Or find and kill process using port 5000
# Linux/macOS:
lsof -i :5000 | grep LISTEN | awk '{print $2}' | xargs kill -9

# Windows (PowerShell):
Get-Process -Id (Get-NetTCPConnection -LocalPort 5000).OwningProcess | Stop-Process
```

---

## Security Testing Methodology

### Test Coverage

| Vulnerability | Test Method | Passing Criteria |
|---|---|---|
| SQL Injection | Parameterized query validation | Rejects malicious SQL syntax |
| Command Injection | Filename validation | Rejects special shell characters |
| Path Traversal | Path boundary checking | Prevents access outside `config/` |
| Hardcoded Secrets | Source code scanning | No secrets in source files |
| Deserialization | File validation | Only allows validated files |
| Debug Mode | Environment checking | Debug disabled by default |

### Test Execution Flow

```
auto_test.py
├── Phase 1: Test input_backup.py (vulnerable)
│   ├── SQL Injection test
│   ├── Command Injection test
│   ├── Path Traversal test
│   ├── Hardcoded Secrets scan
│   └── Environment Variables check
│
├── Phase 2: Test input.py (secured)
│   ├── SQL Injection test (should be blocked)
│   ├── Command Injection test (should be blocked)
│   ├── Path Traversal test (should be blocked)
│   ├── Hardcoded Secrets scan (should be clean)
│   └── Environment Variables check (should be enabled)
│
└── Summary Report
    ├── Test results matrix
    ├── Failure analysis
    └── Overall status: PASS or FAIL
```

---

## Compliance and Standards

### Security Standards Applied

- **OWASP Top 10:** Addresses injection, broken authentication, and sensitive data exposure
- **CWE/SANS Top 25:** Covers common weakness enumeration vulnerabilities
- **PEP 257:** Python docstring conventions
- **PEP 8:** Python style guide compliance

### Remediation Coverage

- ✓ Input validation and sanitization
- ✓ Parameterized queries
- ✓ Secret management
- ✓ Path validation
- ✓ Command escaping
- ✓ Secure defaults

---

## Additional Resources

### Python Security Tools
- [Bandit](https://bandit.readthedocs.io/) - Security issue scanner
- [Pylint](https://www.pylint.org/) - Code quality checker
- [Safety](https://safety.readthedocs.io/) - Dependency vulnerability checker

### OWASP Resources
- [OWASP Top 10 Web Application Security Risks](https://owasp.org/www-project-top-ten/)
- [SQL Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [Command Injection](https://owasp.org/www-community/attacks/Command_Injection)

### Flask Security
- [Flask Security Extension](https://flask-security-too.readthedocs.io/)
- [Flask Best Practices](https://flask.palletsprojects.com/en/2.3.x/security/)

---

## Support and Questions

For questions about the security audit, fixes, or testing:

1. **Review the report.json** for detailed vulnerability information
2. **Check troubleshooting section** above
3. **Run auto_test.py** to verify fixes
4. **Review secured code** in input.py vs input_backup.py

---

## License and Disclaimer

This security audit is for educational and authorized testing purposes only. Unauthorized access to computer systems is illegal. All changes should be implemented only on systems you own or have explicit permission to modify.

**Last Updated:** 2024-12-10  
**Python Version:** 3.8+  
**Flask Version:** 2.3.3+

---

## Quick Reference Card

### Commands Summary

| Task | Command |
|------|---------|
| **Setup (Linux/macOS)** | `bash setup.sh` |
| **Setup (Windows)** | `python -m venv venv` & `pip install -r requirements.txt` |
| **Run Tests (Auto)** | `python auto_test.py` |
| **Run Tests (Linux/macOS)** | `bash run_test.sh` |
| **Run Tests (Windows)** | `run_test.bat` |
| **View Logs** | `tail -f logs/test_run.log` |
| **Run Flask** | `python -m flask run` |
| **Build Docker** | `docker build -t flask-security-audit .` |
| **Docker Tests** | `docker run flask-security-audit python auto_test.py` |

---

**Project Status:** ✓ Complete and Secure
