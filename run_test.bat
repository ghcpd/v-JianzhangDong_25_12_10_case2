@echo off
REM Set environment variables for Windows
set PAYMENT_TOKEN=test_payment_token
set INTERNAL_AUTH=test_internal_auth
set API_KEY=test_api_key
set DB_FILE=appdata.db
if not exist logs mkdir logs
python -u tests\test_security.py > logs\test_run.log 2>&1
IF %ERRORLEVEL% EQU 0 (
    echo %DATE% %TIME% TEST PASSED >> logs\test_run.log
    exit /b 0
) ELSE (
    echo %DATE% %TIME% TEST FAILED >> logs\test_run.log
    exit /b %ERRORLEVEL%
)
