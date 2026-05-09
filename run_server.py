#!/usr/bin/env python
# ============================================================
# Launch FastAPI Server
# ============================================================
import os
import sys
import subprocess

def main():
    """Launch FastAPI server"""
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Check if venv is activated
    if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("⚠️  Virtual environment not activated!")
        print("Please activate the venv first:")
        print("  Windows: .\\venv\\Scripts\\activate")
        print("  Linux/Mac: source venv/bin/activate")
        return
    
    print("🚀 Starting Macy's Scraper Manager...")
    print("📍 Backend: http://localhost:8000")
    print("📍 API Docs: http://localhost:8000/docs")
    print("📍 WebSocket: ws://localhost:8000/ws/logs")
    print("\n⏹️  Press Ctrl+C to stop the server")
    print("=" * 60)
    
    # Start uvicorn server
    try:
        subprocess.run(
            [
                sys.executable, "-m", "uvicorn",
                "api.app:app",
                "--host", "0.0.0.0",
                "--port", "8000",
                "--reload",
                "--log-level", "info",
            ],
            cwd=script_dir,
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
