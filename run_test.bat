@echo off
setlocal
if "%1"=="" (
  set MODULE=input
) else (
  set MODULE=%1
)
set TARGET_MODULE=%MODULE%
python -m pytest -q tests
if %ERRORLEVEL% NEQ 0 (
  exit /b %ERRORLEVEL%
)
