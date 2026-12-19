@echo off
setlocal
cd /d "%~dp0"

set "WEATHER_APP_DATA_DIR=%CD%\data"
set "WEATHER_APP_CACHE_DIR=%CD%\runtime\cache"
set "WEATHER_APP_SNAPSHOT_DIR=%CD%\data\snapshots"
set "WEATHER_APP_PREFERENCE_FILE=%CD%\runtime\preferences\user_preferences.json"

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating Python virtual environment...
    py -3.11 -m venv .venv
    if errorlevel 1 python -m venv .venv
    if errorlevel 1 (
        echo Python 3.11 or newer was not found.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Dependency installation failed.
        pause
        exit /b 1
    )
)

cd source
echo [2/4] Initializing local database...
"..\.venv\Scripts\python.exe" -m flask --app run.py init-db
if errorlevel 1 goto :failed

echo [3/4] Preparing demo wardrobe...
"..\.venv\Scripts\python.exe" -m flask --app run.py seed-demo
if errorlevel 1 goto :failed

echo [4/4] Starting WeatherWear at http://127.0.0.1:5000
start "" http://127.0.0.1:5000
"..\.venv\Scripts\python.exe" -m flask --app run.py run --host 127.0.0.1 --port 5000
exit /b 0

:failed
echo Startup failed. Review the messages above.
pause
exit /b 1
