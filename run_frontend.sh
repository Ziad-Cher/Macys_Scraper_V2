#!/bin/bash
# ============================================================
# Install Frontend Dependencies & Run Development Server
# ============================================================

echo ""
echo "🚀 Starting Macy's Scraper Manager Frontend..."
echo ""

# Change to frontend directory
cd frontend || { echo "❌ frontend directory not found"; exit 1; }

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing frontend dependencies..."
    npm install
    if [ $? -ne 0 ]; then
        echo "❌ Failed to install dependencies"
        exit 1
    fi
fi

echo ""
echo "📍 Frontend Dev Server: http://localhost:5173"
echo "📍 Backend API: http://localhost:8000"
echo ""
echo "⏹️  Press Ctrl+C to stop"
echo "============================================================"
echo ""

# Run dev server
npm run dev
