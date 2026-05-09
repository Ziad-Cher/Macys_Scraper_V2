# ============================================================
# ASGI Entry Point - Fixes Windows asyncio subprocess issue
# ============================================================
# This file configures the event loop BEFORE FastAPI starts,
# ensuring Playwright subprocess creation works correctly.
# ============================================================

import sys
import asyncio

# FIX: Set event loop policy BEFORE anything else
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Now import FastAPI
from api.app import app

# This is what uvicorn will call
__all__ = ['app']
