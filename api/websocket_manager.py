# ============================================================
# WebSocket Manager for Real-time Logs
# ============================================================
from typing import Set, Dict, List
from datetime import datetime
import asyncio
import json


class WebSocketManager:
    """
    Manages WebSocket connections and broadcasts logs in real-time.
    Clients connect to receive live logging updates.
    """

    def __init__(self):
        self.active_connections: Set = set()
        self.log_history: List[Dict] = []
        self.max_history = 1000  # Keep last 1000 logs

    async def connect(self, websocket):
        """Register a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.add(websocket)
        
        # Send current log history to new client
        for log in self.log_history:
            try:
                await websocket.send_json(log)
            except Exception:
                pass

    async def disconnect(self, websocket):
        """Remove a WebSocket connection"""
        self.active_connections.discard(websocket)

    async def broadcast(self, message: Dict):
        """
        Broadcast a log message to all connected clients.
        Also stores in history.
        """
        # Store in history
        self.log_history.append(message)
        if len(self.log_history) > self.max_history:
            self.log_history.pop(0)

        # Broadcast to all connected clients
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.add(connection)

        # Clean up disconnected clients
        for conn in disconnected:
            self.active_connections.discard(conn)

    async def send_personal(self, websocket, message: Dict):
        """Send message to a specific client"""
        try:
            await websocket.send_json(message)
        except Exception:
            pass

    def create_log_entry(self, level: str, message: str, category: str = None) -> Dict:
        """Create a formatted log entry"""
        return {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "message": message,
            "category": category,
        }

    async def log_info(self, message: str, category: str = None):
        """Log INFO level message"""
        entry = self.create_log_entry("INFO", message, category)
        await self.broadcast(entry)

    async def log_warning(self, message: str, category: str = None):
        """Log WARNING level message"""
        entry = self.create_log_entry("WARNING", message, category)
        await self.broadcast(entry)

    async def log_error(self, message: str, category: str = None):
        """Log ERROR level message"""
        entry = self.create_log_entry("ERROR", message, category)
        await self.broadcast(entry)

    async def log_debug(self, message: str, category: str = None):
        """Log DEBUG level message"""
        entry = self.create_log_entry("DEBUG", message, category)
        await self.broadcast(entry)

    def get_history(self, limit: int = 100) -> List[Dict]:
        """Get recent log history"""
        return self.log_history[-limit:]

    def clear_history(self):
        """Clear log history"""
        self.log_history.clear()


# Global instance
ws_manager = WebSocketManager()
