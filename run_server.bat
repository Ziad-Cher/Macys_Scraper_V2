@echo off
REM ============================================================
REM Launch FastAPI Server (Windows)
REM ============================================================

echo.
echo 🚀 Starting Macy's Scraper Manager Backend...
echo 📍 Backend: http://localhost:8000
echo 📍 API Docs: http://localhost:8000/docs
echo 📍 WebSocket: ws://localhost:8000/ws/logs
echo.
echo ⏹️  Press Ctrl+C to stop the server
echo ============================================================
echo.

REM Activate venv if not already activated
if not defined VIRTUAL_ENV (
    call venv\Scripts\activate.bat
    if errorlevel 1 (
        echo ❌ Failed to activate virtual environment
        exit /b 1
    )
)

REM Run uvicorn server
python -m uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload --log-level info

if errorlevel 1 (
    echo ❌ Server failed to start
    exit /b 1
)

pause
