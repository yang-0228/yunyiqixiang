@echo off
setlocal
cd /d "%~dp0"
set "WEATHER_APP_DATA_DIR=%CD%\data"
set "WEATHER_APP_SNAPSHOT_DIR=%CD%\data\snapshots"
set "WEATHER_APP_CACHE_DIR=%CD%\runtime\test-cache"
if not exist "runtime" mkdir "runtime"

if not exist ".venv\Scripts\python.exe" (
    echo Please run start.bat once to install dependencies.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -c "import pytest" >nul 2>nul
if errorlevel 1 (
    echo Installing test dependencies...
    ".venv\Scripts\python.exe" -m pip install -r requirements-test.txt
    if errorlevel 1 goto :failed
)

cd source
"..\.venv\Scripts\python.exe" -m pytest -q --basetemp "..\runtime\pytest-temp"
exit /b %errorlevel%

:failed
echo Test dependency installation failed.
pause
exit /b 1
