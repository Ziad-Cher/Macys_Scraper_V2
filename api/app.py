# ============================================================
# FastAPI Application
# ============================================================
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from api.routes import scraper, files, config
from api.websocket_manager import ws_manager
from utils.logger import setup_logging, get_logger

# Setup logging
setup_logging(level="INFO")
logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Macy's Scraper Manager",
    description="Web UI for managing Macy's product scraping",
    version="2.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(scraper.router)
app.include_router(files.router)
app.include_router(config.router)


# ----------------------------------------------------------
# WebSocket Endpoint for Real-time Logs
# ----------------------------------------------------------
@app.websocket("/ws/logs")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time log streaming"""
    await ws_manager.connect(websocket)
    logger.info("Client connected to WebSocket")

    try:
        while True:
            # Keep connection alive, handle incoming messages if needed
            data = await websocket.receive_text()
            # Echo back or process commands
            await ws_manager.send_personal(
                websocket,
                {"message": "Echo: " + data, "type": "echo"}
            )
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
        logger.info("Client disconnected from WebSocket")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await ws_manager.disconnect(websocket)


# ----------------------------------------------------------
# Static Files (React Frontend)
# ----------------------------------------------------------
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")

if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


# ----------------------------------------------------------
# Root Route
# ----------------------------------------------------------
@app.get("/")
async def root():
    """Serve React app"""
    index_file = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file, media_type="text/html")
    return {"message": "Macy's Scraper Manager API"}


# ----------------------------------------------------------
# Health Check
# ----------------------------------------------------------
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Macy's Scraper Manager",
        "version": "2.0.0",
    }


# ----------------------------------------------------------
# Startup/Shutdown Events
# ----------------------------------------------------------
@app.on_event("startup")
async def startup_event():
    """Run on startup"""
    logger.info("🚀 FastAPI Server starting...")
    await ws_manager.log_info("🚀 FastAPI Server started")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on shutdown"""
    logger.info("🛑 FastAPI Server shutting down...")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
