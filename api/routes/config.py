# ============================================================
# Configuration Routes
# ============================================================
from fastapi import APIRouter
from pydantic import BaseModel
from api.models import SettingsResponse
from api.websocket_manager import ws_manager
from api.settings_state import current_settings

router = APIRouter(prefix="/api/config", tags=["config"])


class CategoriesRequest(BaseModel):
    """Request model for updating categories"""
    categories: list


@router.get("/settings", response_model=SettingsResponse)
async def get_settings():
    """Get current scraper settings"""
    return SettingsResponse(
        headless=current_settings.headless,
        batch_size=current_settings.batch_size,
        min_delay_seconds=current_settings.min_delay_seconds,
        max_delay_seconds=current_settings.max_delay_seconds,
        max_concurrent_categories=current_settings.max_concurrent_categories,
        categories=current_settings.categories,
    )


@router.put("/settings")
async def update_settings(settings: SettingsResponse):
    """Update scraper settings"""
    global current_settings

    current_settings.headless = settings.headless
    current_settings.batch_size = settings.batch_size
    current_settings.min_delay_seconds = settings.min_delay_seconds
    current_settings.max_delay_seconds = settings.max_delay_seconds
    current_settings.max_concurrent_categories = settings.max_concurrent_categories

    await ws_manager.log_info("Settings updated via API")

    return {
        "status": "updated",
        "settings": settings.dict(),
    }


@router.get("/delays")
async def get_delay_settings():
    """Get current delay settings"""
    return {
        "min_delay_seconds": current_settings.min_delay_seconds,
        "max_delay_seconds": current_settings.max_delay_seconds,
    }


@router.put("/delays")
async def update_delays(min_delay: float, max_delay: float):
    """Update delay settings"""
    global current_settings

    if min_delay < 0 or max_delay < min_delay:
        return {"error": "Invalid delay values"}

    current_settings.min_delay_seconds = min_delay
    current_settings.max_delay_seconds = max_delay

    await ws_manager.log_info(f"Delays updated: {min_delay}s - {max_delay}s")

    return {
        "min_delay": min_delay,
        "max_delay": max_delay,
    }


@router.get("/categories")
async def get_available_categories():
    """Get list of available categories"""
    return {
        "available_categories": list(current_settings.category_urls.keys()),
        "selected_categories": current_settings.categories,
        "total_available": len(current_settings.category_urls),
    }


@router.put("/categories")
async def update_categories(request: CategoriesRequest):
    """Update selected categories"""
    global current_settings

    # Validate categories
    available = list(current_settings.category_urls.keys())
    for cat in request.categories:
        if cat not in available:
            return {
                "error": f"Invalid category '{cat}'. Available: {available}"
            }

    current_settings.categories = request.categories
    await ws_manager.log_info(f"Categories updated: {request.categories}")

    return {
        "status": "updated",
        "selected_categories": request.categories,
    }
