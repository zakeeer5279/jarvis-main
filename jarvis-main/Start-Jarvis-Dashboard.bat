@echo off
setlocal
cd /d "%~dp0"
echo Starting Jarvis local dashboard...
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" "dashboard\server.py"
) else if exist "..\.venv\Scripts\python.exe" (
  "..\.venv\Scripts\python.exe" "dashboard\server.py"
) else (
  py -3.12 "dashboard\server.py"
)
if errorlevel 1 (
  echo.
  echo Jarvis could not start. Check Python and install requirements.
  pause
)
