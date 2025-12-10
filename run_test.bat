@echo off
python run_checks.py input_backup.py --expect=vulnerable
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%
python run_checks.py input.py --expect=secure
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%
echo All checks completed successfully.
exit /b 0