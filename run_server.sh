#!/bin/bash
# ============================================================
# Launch FastAPI Server (Linux/Mac)
# ============================================================

echo ""
echo "🚀 Starting Macy's Scraper Manager Backend..."
echo "📍 Backend: http://localhost:8000"
echo "📍 API Docs: http://localhost:8000/docs"
echo "📍 WebSocket: ws://localhost:8000/ws/logs"
echo ""
echo "⏹️  Press Ctrl+C to stop the server"
echo "============================================================"
echo ""

# Activate venv
source venv/bin/activate || { echo "❌ Failed to activate virtual environment"; exit 1; }

# Run uvicorn server
python -m uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload --log-level info
