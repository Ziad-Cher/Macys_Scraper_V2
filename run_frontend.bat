@echo off
REM ============================================================
REM Install Frontend Dependencies & Run Development Server
REM ============================================================

echo.
echo 🚀 Starting Macy's Scraper Manager Frontend...
echo.

REM Change to frontend directory
cd frontend
if errorlevel 1 (
    echo ❌ frontend directory not found
    exit /b 1
)

REM Check if node_modules exists
if not exist "node_modules" (
    echo 📦 Installing frontend dependencies...
    call npm install
    if errorlevel 1 (
        echo ❌ Failed to install dependencies
        exit /b 1
    )
)

echo.
echo 📍 Frontend Dev Server: http://localhost:5173
echo 📍 Backend API: http://localhost:8000
echo.
echo ⏹️  Press Ctrl+C to stop
echo ============================================================
echo.

REM Run dev server
call npm run dev
if errorlevel 1 (
    echo ❌ Failed to start dev server
    exit /b 1
)
