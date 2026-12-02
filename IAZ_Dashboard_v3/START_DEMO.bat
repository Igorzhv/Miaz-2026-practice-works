@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto fail
".venv\Scripts\python.exe" -c "import fastapi,uvicorn" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install fastapi uvicorn
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" launch.py --demo
pause
exit /b
:fail
echo Install Python 3.10+ and check internet access. Then retry.
pause
