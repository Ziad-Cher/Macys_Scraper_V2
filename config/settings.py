# ============================================================
# Project Settings & Configuration
# Central place for all tuneable parameters: URLs, delays,
# concurrency limits, output paths, and browser options.
# ============================================================

import os
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Settings:
    """
    Immutable-ish configuration object consumed by every module.
    Adjust values here instead of hard-coding them elsewhere.
    """

    # ----------------------------------------------------------
    # Target URL – the only required external input
    # ----------------------------------------------------------
    base_url: str = "https://www.macys.com"

    # ----------------------------------------------------------
    # Beauty categories we want to scrape
    # ----------------------------------------------------------
    categories: List[str] = field(
        default_factory=lambda: [
            "fragrance",
            "skincare",
            "makeup",
            "haircare",
        ]
    )

    # ----------------------------------------------------------
    # Category URL patterns (for URL-based page parallelization)
    # Page 1:  {base_url}{base_path}?id={id}
    # Page N:  {base_url}{base_path}/Pageindex/{N}?id={id}
    # ----------------------------------------------------------
    category_urls: Dict[str, Dict[str, str]] = field(
        default_factory=lambda: {
            "fragrance": {
                "base_path": "/shop/makeup-and-perfume/all-fragrance",
                "id": "277259",
            },
            "skincare": {
                "base_path": "/shop/makeup-and-perfume/skin-care",
                "id": "30078",
            },
            "makeup": {
                "base_path": "/shop/makeup-and-perfume/makeup",
                "id": "30077",
            },
            "haircare": {
                "base_path": "/shop/makeup-and-perfume/hair-care",
                "id": "60600",
            },
        }
    )

    # ----------------------------------------------------------
    # Rate-limiting / politeness settings
    # Respect Macy's servers – add delays between actions
    # ----------------------------------------------------------
    min_delay_seconds: float = 2.0        # minimum wait between requests
    max_delay_seconds: float = 5.0        # maximum wait (random in range)
    tab_open_delay: float = 3.0           # stagger delay before each new tab
    page_load_timeout_ms: int = 60_000    # timeout for page navigation
    action_timeout_ms: int = 30_000       # timeout for clicks / waits

    # ----------------------------------------------------------
    # Parallelization settings
    # How many browser contexts (tabs) run concurrently
    # ----------------------------------------------------------
    max_concurrent_categories: int = 1    # categories scraped in parallel
    max_concurrent_pages: int = 2         # pages within a category (parallel tabs)
    max_concurrent_review_tabs: int = 1   # parallel tabs for review scraping per category

    max_pages_per_category: int = 0       # 0 = no limit; >0 = stop after N pages
    max_products_per_category: int = 0    # 0 = all products; >0 = limit for testing

    # ----------------------------------------------------------
    # Brand exclusion lists (per category)
    # Products whose brand matches any entry are skipped.
    # ----------------------------------------------------------
    haircare_excluded_brands: List[str] = field(
        default_factory=lambda: [
            "2028",
            "Baxter Of California",
            "by Adina Eden",
            "Byootique",
            "Drybar",
            "DS Laboratories",
            "Dyson",
            "FOREO",
            "GA.MA. Italy Professional",
            "GAMMA+",
            "GHD",
            "Ghostface",
            "Grande Cosmetics",
            "Hairmax",
            "Harry Potter",
            "Headbands of Hope",
            "Hello Kitty",
            "INK+ALLOY",
            "Kuromi",
            "L'ange",
            "LUCE",
            "Machete",
            "Mason Pearson",
            "My Melody",
            "NIGHT",
            "PATTERN Beauty by Tracee Ellis Ross",
            "pmd",
            "Pokemon",
            "Prospera",
            "PURECODE",
            "PURSONIC",
            "Shark",
            "Silk'N",
            "Slip",
            "Soho Style",
            "Solaris Laboratories NY",
            "Stranger Things",
            "StyleCraft Professional",
            "SUPER MARIO",
            "Sutra Beauty",
            "T3",
            "Tangle Teezer",
            "The Crème Shop",
            "TSEATJEWELRY",
            "Virtue",
            "Wet Brush",
        ]
    )

    # ----------------------------------------------------------
    # Review scraping targets
    # We consider a product's reviews "complete" when we've
    # scraped between min and max % of the total review count.
    # ----------------------------------------------------------
    review_min_target_pct: float = 0.80   # stop is OK once we hit 80%
    review_max_target_pct: float = 0.90   # aim for up to 90%

    # ----------------------------------------------------------
    # Browser configuration
    # ----------------------------------------------------------
    headless: bool = True                 # set True for CI / production
    slow_mo: int = 0                      # ms to slow down every action (debug)
    viewport_width: int = 1920
    viewport_height: int = 1080
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    # ----------------------------------------------------------
    # Output / data paths
    # ----------------------------------------------------------
    data_dir: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "output")

    # ----------------------------------------------------------
    # Retry settings
    # ----------------------------------------------------------
    max_retries: int = 3                  # retries on transient failures
    retry_delay_seconds: float = 5.0      # wait before retrying

    # ----------------------------------------------------------
    # Batch / Pause-Resume Processing
    # ----------------------------------------------------------
    batch_size: int = 10                  # products per batch for pause/resume
    resume_from_failed: bool = False      # if True, only re-scrape failed URLs
    
    # ----------------------------------------------------------
    # Logging
    # ----------------------------------------------------------
    log_level: str = "INFO"
    log_file: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scraper.log")
