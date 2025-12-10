@echo off
echo Running tests...

REM Check if app starts
start /B python input.py
timeout /t 5 /nobreak >nul
tasklist /FI "IMAGENAME eq python.exe" 2>NUL | find /I /N "python.exe">NUL
if %ERRORLEVEL% EQU 0 (
    echo App started successfully
    taskkill /F /IM python.exe >nul 2>&1
    exit /b 0
) else (
    echo App failed to start
    exit /b 1
)