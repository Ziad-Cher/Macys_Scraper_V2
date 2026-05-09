# ============================================================
# Scraper Routes - API endpoints for scraping operations
# ============================================================
from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict
import asyncio
import os

from config.settings import Settings
from scraper.pipeline import ScrapingPipeline
from scraper.batch_processor import BatchProcessor
from api.models import (
    ScraperStartRequest,
    ScraperStatusResponse,
    ScraperConfigRequest,
)
from api.websocket_manager import ws_manager
from api.settings_state import current_settings
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/scraper", tags=["scraper"])

# Global state for scraping
scraper_state = {
    "is_running": False,
    "current_category": None,
    "progress": 0.0,
    "products_found": 0,
    "urls_processed": 0,
    "urls_failed": 0,
}


@router.get("/status", response_model=ScraperStatusResponse)
async def get_scraper_status():
    """Get current scraper status"""
    return ScraperStatusResponse(
        status="running" if scraper_state["is_running"] else "idle",
        current_category=scraper_state["current_category"],
        progress=scraper_state["progress"],
        products_found=scraper_state["products_found"],
        urls_processed=scraper_state["urls_processed"],
        urls_failed=scraper_state["urls_failed"],
    )


@router.post("/start")
async def start_scraping(request: ScraperStartRequest, background_tasks: BackgroundTasks):
    """Start scraping for a category"""
    print(f"\n🔴 [ROUTE] POST /start called with category={request.category}, mode={request.mode}")
    
    if scraper_state["is_running"]:
        raise HTTPException(status_code=400, detail="Scraper is already running")

    # Validate category
    if request.category not in current_settings.category_urls:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Available: {list(current_settings.category_urls.keys())}"
        )

    # Update settings with selected category
    current_settings.categories = [request.category]
    current_settings.batch_size = request.batch_size

    # Reset state
    scraper_state["is_running"] = True
    scraper_state["current_category"] = request.category
    scraper_state["progress"] = 0.0
    scraper_state["products_found"] = 0
    scraper_state["urls_processed"] = 0
    scraper_state["urls_failed"] = 0

    await ws_manager.log_info(f"Starting {request.mode} scraping for {request.category}")
    print(f"🟡 [ROUTE] About to create_task for {request.category}")

    # Start scraping in background using asyncio.create_task instead of BackgroundTasks
    if request.mode == "resume-failed":
        task = asyncio.create_task(_run_resume_failed(request.category, current_settings))
        print(f"🟢 [ROUTE] Created task for resume-failed: {task}")
    else:
        task = asyncio.create_task(_run_scraper(request.category, request.mode, current_settings))
        print(f"🟢 [ROUTE] Created task for scraping: {task}")

    return {"status": "started", "category": request.category}


@router.post("/stop")
async def stop_scraping():
    """Stop current scraping operation"""
    if not scraper_state["is_running"]:
        raise HTTPException(status_code=400, detail="No scraper is running")

    scraper_state["is_running"] = False
    await ws_manager.log_warning("Scraping stopped by user")
    return {"status": "stopped"}


async def _run_scraper(category: str, mode: str, settings: Settings):
    """Run scraping in background"""
    print(f"\n⭐ [SCRAPER] _run_scraper started for {category}, mode={mode}")
    try:
        print(f"⭐ [SCRAPER] Initializing scraper for {category}")
        await ws_manager.log_info(f"Initializing scraper for {category}")

        if mode == "products":
            print(f"⭐ [SCRAPER] Creating ScrapingPipeline instance")
            pipeline = ScrapingPipeline(settings)
            print(f"⭐ [SCRAPER] Running pipeline.run()...")
            results = await pipeline.run()
            print(f"⭐ [SCRAPER] Pipeline completed! Results: {results}")
            scraper_state["products_found"] = results.get(category, 0)
            scraper_state["urls_processed"] = results.get(category, 0)

        elif mode == "reviews":
            print(f"⭐ [SCRAPER] Creating ReviewPipeline instance")
            from scraper.review_pipeline import ReviewPipeline
            review_pipeline = ReviewPipeline(settings)
            print(f"⭐ [SCRAPER] Running review pipeline...")
            results = await review_pipeline.run()
            print(f"⭐ [SCRAPER] Review pipeline completed! Results: {results}")
            scraper_state["products_found"] = results.get(category, 0)

        print(f"✅ [SCRAPER] Scraping completed for {category}")
        await ws_manager.log_info(
            f"✅ Scraping completed for {category}",
            category=category
        )

    except Exception as e:
        print(f"❌ [SCRAPER] ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        logger.error(f"Scraping error: {type(e).__name__}: {str(e)}", exc_info=True)
        await ws_manager.log_error(f"❌ Scraping error: {str(e)}", category=category)
    finally:
        print(f"⭐ [SCRAPER] _run_scraper finished for {category}")
        scraper_state["is_running"] = False
        scraper_state["current_category"] = None


async def _run_resume_failed(category: str, settings: Settings):
    """Resume scraping failed URLs in background"""
    try:
        logger.info(f"Backend: Starting resume-failed for {category}")
        await ws_manager.log_info(f"Starting resume-failed for {category}")

        batch_processor = BatchProcessor(settings)
        logger.info(f"Backend: Created BatchProcessor instance")
        results = await batch_processor.process_failed_urls(category)

        scraper_state["urls_processed"] = results.get("successful", 0)
        scraper_state["urls_failed"] = results.get("failed", 0)

        await ws_manager.log_info(
            f"✅ Resume completed: {results['successful']} success, {results['failed']} failed",
            category=category
        )

    except Exception as e:
        logger.error(f"Resume error: {type(e).__name__}: {str(e)}", exc_info=True)
        await ws_manager.log_error(f"❌ Resume error: {str(e)}", category=category)
    finally:
        scraper_state["is_running"] = False
        scraper_state["current_category"] = None


@router.get("/categories")
async def get_available_categories():
    """Get list of available categories"""
    return {
        "categories": list(current_settings.category_urls.keys()),
        "total": len(current_settings.category_urls)
    }
