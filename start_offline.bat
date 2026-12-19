@echo off
setlocal
cd /d "%~dp0"
set "WEATHER_OFFLINE_ONLY=1"
set "CITY_SEARCH_LOCAL_ONLY=1"
set "WEATHER_APP_DATA_DIR=%CD%\data"
set "WEATHER_APP_CACHE_DIR=%CD%\runtime\cache"
set "WEATHER_APP_SNAPSHOT_DIR=%CD%\data\snapshots"
set "WEATHER_APP_PREFERENCE_FILE=%CD%\runtime\preferences\user_preferences.json"

if not exist ".venv\Scripts\python.exe" (
    echo Please run start.bat once to install dependencies.
    pause
    exit /b 1
)

cd source
"..\.venv\Scripts\python.exe" -m flask --app run.py init-db
if errorlevel 1 goto :failed
start "" http://127.0.0.1:5000
"..\.venv\Scripts\python.exe" -m flask --app run.py run --host 127.0.0.1 --port 5000
exit /b 0

:failed
echo Offline startup failed.
pause
exit /b 1
