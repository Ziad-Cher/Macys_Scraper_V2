# ============================================================
# Pydantic Models for FastAPI
# ============================================================
from pydantic import BaseModel
from typing import Optional, Dict, List


# ----------------------------------------------------------
# Scraper Status Models
# ----------------------------------------------------------
class ScraperStatusResponse(BaseModel):
    """Response model for scraper status"""
    status: str  # "idle", "running", "paused", "error"
    current_category: Optional[str] = None
    progress: float = 0.0  # 0-100
    current_message: str = ""
    products_found: int = 0
    urls_processed: int = 0
    urls_failed: int = 0


class ScraperConfigRequest(BaseModel):
    """Request model for scraper configuration"""
    category: str
    headless: bool = True
    batch_size: int = 10
    max_pages: int = 0
    max_products: int = 0
    min_delay: float = 1.0
    max_delay: float = 3.0
    concurrency: int = 1


class ScraperStartRequest(BaseModel):
    """Request model to start scraping"""
    category: str
    mode: str = "products"  # "products", "reviews", "both", "resume-failed"
    batch_size: int = 10


# ----------------------------------------------------------
# File Management Models
# ----------------------------------------------------------
class FileInfo(BaseModel):
    """Info about a CSV file"""
    filename: str
    path: str
    size_bytes: int
    rows: int
    category: str
    file_type: str  # "products", "processed_urls", "failed_urls", "reviews"


class FilePreviewResponse(BaseModel):
    """Preview of file contents"""
    filename: str
    headers: List[str]
    total_rows: int
    preview_rows: List[Dict]  # First 10 rows


class DirectoryListResponse(BaseModel):
    """Response with list of files"""
    files: List[FileInfo]
    total_files: int


# ----------------------------------------------------------
# Configuration Models
# ----------------------------------------------------------
class SettingsResponse(BaseModel):
    """Current scraper settings"""
    headless: bool
    batch_size: int
    min_delay_seconds: float
    max_delay_seconds: float
    max_concurrent_categories: int
    categories: List[str]


# ----------------------------------------------------------
# Statistics Models
# ----------------------------------------------------------
class CategoryStats(BaseModel):
    """Statistics for a category"""
    category: str
    total_products: int
    processed_urls: int
    failed_urls: int
    success_rate: float


class GlobalStatsResponse(BaseModel):
    """Global statistics"""
    total_products: int
    total_processed_urls: int
    total_failed_urls: int
    categories: Dict[str, CategoryStats]
    last_updated: Optional[str] = None


# ----------------------------------------------------------
# Logging Models
# ----------------------------------------------------------
class LogEntry(BaseModel):
    """A single log entry"""
    timestamp: str
    level: str  # "DEBUG", "INFO", "WARNING", "ERROR"
    message: str
    category: Optional[str] = None


class LogsResponse(BaseModel):
    """Response with log entries"""
    logs: List[LogEntry]
    total_entries: int
