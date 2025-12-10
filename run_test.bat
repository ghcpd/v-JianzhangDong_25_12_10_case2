@echo off
echo Running pytest...
python -m pytest --version >NUL 2>&1
IF %ERRORLEVEL% NEQ 0 (
  echo pytest is not available, falling back to run_local_tests.py
  if "%~1"=="" (
    python run_local_tests.py
  ) else (
    python run_local_tests.py %~1
  )
  exit /b %ERRORLEVEL%
) else (
  if "%~1"=="" (
    python -m pytest -q
  ) else (
    python -m pytest -q %~1
  )
)
IF %ERRORLEVEL% NEQ 0 (
  echo pytest failed with exit code %ERRORLEVEL%
  exit /b %ERRORLEVEL%
)
echo pytest completed successfully
exit /b 0
