# ============================================================
# Pagination Handler
# ============================================================
# URL-BASED pagination for the parallel pipeline:
#   • get_page_url(category, page_num) → builds the direct URL
#   • generate_all_urls(category, N)   → list of URLs 1 … N
#   • get_total_pages(page)            → reads the pagination bar
#     on page 1 and returns the highest page number
#
# Uses the PAGE_DETECTION dict from config/selectors.py.
# ============================================================

import re
from typing import List

from playwright.async_api import Page

from config.selectors import PAGE_DETECTION
from config.settings import Settings
from utils.logger import get_logger

logger = get_logger(__name__)


class PaginationHandler:
    """
    Builds page URLs and detects total page count for
    the URL-based parallel scraping pipeline.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.max_pages = settings.max_pages_per_category

    # ==========================================================
    # URL generation
    # ==========================================================

    def get_page_url(self, category: str, page_num: int) -> str:
        """
        Build the full URL for a given category and page number.

        Page 1:  {base_url}{base_path}?id={cat_id}
        Page N:  {base_url}{base_path}/Pageindex/{N}?id={cat_id}
        """
        cat_config = self.settings.category_urls[category]
        base_path = cat_config["base_path"]
        cat_id = cat_config["id"]

        if page_num == 1:
            return f"{self.settings.base_url}{base_path}?id={cat_id}"
        return f"{self.settings.base_url}{base_path}/Pageindex/{page_num}?id={cat_id}"

    def generate_all_urls(self, category: str, total_pages: int) -> List[str]:
        """Return a list of URLs for pages 1 … total_pages."""
        return [self.get_page_url(category, n) for n in range(1, total_pages + 1)]

    # ==========================================================
    # Total page detection
    # ==========================================================

    async def get_total_pages(self, page: Page) -> int:
        """
        Detect the total number of pages from the pagination bar
        on the currently loaded page.

        Strategy:
          1. Find all <a> elements whose aria-label matches
             "Page N, Button" (the page-number links).
          2. Parse the page numbers via regex.
          3. Return the maximum.

        Falls back to 1 if no pagination is found.
        """
        try:
            selector = PAGE_DETECTION["page_number_links"]
            page_links = page.locator(selector)

            # Wait a moment for pagination to render
            try:
                await page_links.first.wait_for(state="visible", timeout=5_000)
            except Exception:
                logger.info("No pagination bar found — assuming single page.")
                return 1

            count = await page_links.count()
            if count == 0:
                logger.info("No pagination links found — single page category.")
                return 1

            max_page = 1
            for i in range(count):
                label = await page_links.nth(i).get_attribute("aria-label")
                if label:
                    match = re.search(r"Page\s+(\d+)", label)
                    if match:
                        num = int(match.group(1))
                        if num > max_page:
                            max_page = num

            logger.info("Detected %d total pages from pagination bar.", max_page)
            return max_page

        except Exception as exc:
            logger.warning(
                "Failed to detect total pages: %s — defaulting to 1.", exc
            )
            return 1
