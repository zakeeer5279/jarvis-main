@echo off
setlocal
cd /d "%~dp0"
if exist "..\.venv\Scripts\python.exe" (
  "..\.venv\Scripts\python.exe" "dashboard\desktop.py"
) else if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" "dashboard\desktop.py"
) else (
  py -3.12 "dashboard\desktop.py"
)
pause
