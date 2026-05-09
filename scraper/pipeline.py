# ============================================================
# Scraping Pipeline  (Orchestrator)
# ============================================================
"""
Scraping Pipeline
=================
Orchestrates the full scraping workflow:
1. Launches browser with stealth settings
2. Handles initial popup
3. Runs categories in parallel (asyncio.gather + Semaphore)
4. Within each category: scrapes pages in parallel (URL-based tabs)
5. Visits each product page to scrape its first review (parallel tabs)
6. Exports merged product + review data to CSV

Architecture:
  ┌──────────────────────────────────────────────────────┐
  │                  asyncio.gather()                    │
  │                                                      │
  │  ┌─ Context 1 ──────────────────────────────────┐   │
  │  │  FRAGRANCE                                    │   │
  │  │                                               │   │
  │  │  Phase 1: Listing pages (parallel tabs)       │   │
  │  │  ┌─ Tab 1: Page 1 ─┐ ┌─ Tab 2: Page 2 ─┐   │   │
  │  │  │  Scrape cards    │ │  Scrape cards    │   │   │
  │  │  └──────────────────┘ └──────────────────┘   │   │
  │  │                                               │   │
  │  │  Phase 2: Product reviews (parallel tabs)     │   │
  │  │  ┌─ Tab A: Prod 1 ─┐ ┌─ Tab B: Prod 2 ─┐   │   │
  │  │  │  1st review      │ │  1st review      │   │   │
  │  │  └──────────────────┘ └──────────────────┘   │   │
  │  └──────────────────────────────────────────────┘   │
  └──────────────────────────────────────────────────────┘

Parallelization:
  • Categories are scraped concurrently using
    asyncio.Semaphore (settings.max_concurrent_categories).
  • Within each category, pages are scraped concurrently in
    separate tabs (settings.max_concurrent_pages).
  • After listing scrape, product pages are visited in parallel
    tabs (settings.max_concurrent_review_tabs) to get reviews.
  • No click-based pagination — each page is opened via its
    direct URL (/Pageindex/N), so tabs never wait on each other.
  • Deduplication by SKU happens after all pages are collected.
"""

import asyncio
import random
from typing import Dict, List

from config.settings import Settings
from config.selectors import CATEGORY_NAMES
from scraper.browser import BrowserManager
from scraper.navigator import Navigator
from scraper.product_scraper import ProductScraper
from scraper.pagination import PaginationHandler
from data.exporter import DataExporter
from utils.logger import get_logger

logger = get_logger(__name__)


class ScrapingPipeline:
    """
    High-level orchestrator.  Call `run()` to execute the full
    scraping workflow for all configured categories.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.navigator = Navigator(settings)
        self.pagination = PaginationHandler(settings)
        self.exporter = DataExporter(settings)

        # Semaphore limits how many categories run at once
        self._cat_sem = asyncio.Semaphore(settings.max_concurrent_categories)

    # ----------------------------------------------------------
    # Public entry point
    # ----------------------------------------------------------
    async def run(self) -> Dict[str, int]:
        """
        Execute the complete pipeline.

        Returns a dict mapping category name → number of
        products scraped.
        """
        logger.info("=" * 60)
        logger.info("Starting Macy's Beauty Scraping Pipeline")
        logger.info("Categories : %s", self.settings.categories)
        logger.info(
            "Parallelism: %d categories × %d pages (concurrent tabs)",
            self.settings.max_concurrent_categories,
            self.settings.max_concurrent_pages,
        )
        logger.info("=" * 60)

        results: Dict[str, int] = {}

        async with BrowserManager(self.settings) as browser_mgr:
            # One async task per category — bounded by _cat_sem
            tasks = [
                self._scrape_category(browser_mgr, category)
                for category in self.settings.categories
            ]
            category_results = await asyncio.gather(
                *tasks, return_exceptions=True
            )

            for category, result in zip(
                self.settings.categories, category_results
            ):
                if isinstance(result, Exception):
                    logger.error("Category '%s' failed: %s", category, result)
                    results[category] = 0
                else:
                    results[category] = result

        # ----------------------------------------------------------
        # Summary
        # ----------------------------------------------------------
        logger.info("=" * 60)
        logger.info("Pipeline complete.  Summary:")
        for cat, count in results.items():
            logger.info("  • %-12s : %d products", cat, count)
        logger.info("=" * 60)

        return results

    # ----------------------------------------------------------
    # Scrape a single category  (URL-based parallel pages)
    # ----------------------------------------------------------
    async def _scrape_category(
        self, browser_mgr: BrowserManager, category: str
    ) -> int:
        """
        Full flow for one category:
        1. Open page 1 via direct URL, dismiss popup, detect
           total page count from the pagination bar.
        2. Scrape page 1.
        3. Generate URLs for pages 2 … N.
        4. Scrape remaining pages in parallel tabs (bounded
           by a per-category semaphore).
        5. Deduplicate all products by SKU.
        6. Scrape first review for each product in parallel tabs.
        7. Export to CSV.
        """
        async with self._cat_sem:
            display = CATEGORY_NAMES.get(category, category)
            logger.info("[%s] Starting URL-based parallel scraping …", display)

            context = await browser_mgr.new_context()
            all_products: List[dict] = []

            # Per-category semaphore for page-level parallelism
            page_sem = asyncio.Semaphore(self.settings.max_concurrent_pages)

            try:
                # ── Step 0: Warm up context (homepage visit) ─────
                warmup_page = await browser_mgr.new_page(context)
                await self.navigator.warm_up_context(warmup_page)
                await warmup_page.close()

                # ── Step 1: Page 1 — detect total pages ──────────
                page1_url = self.pagination.get_page_url(category, 1)
                page1 = await browser_mgr.new_page(context)
                await self.navigator.navigate_to_page_url(
                    page1, page1_url, dismiss_popup=True
                )

                total_pages = await self.pagination.get_total_pages(page1)
                if self.settings.max_pages_per_category > 0:
                    total_pages = min(
                        total_pages, self.settings.max_pages_per_category
                    )

                logger.info(
                    "[%s] Total pages to scrape: %d", display, total_pages
                )

                # ── Step 2: Scrape page 1 ────────────────────────
                scraper = ProductScraper(page1, category)
                products_p1 = await scraper.scrape_page()
                all_products.extend(products_p1)
                logger.info(
                    "[%s] Page 1 → %d products", display, len(products_p1)
                )
                await page1.close()

                # ── Step 3: Scrape pages 2 … N in parallel tabs ──
                if total_pages > 1:
                    remaining = list(range(2, total_pages + 1))
                    logger.info(
                        "[%s] Launching parallel scrape for pages 2–%d "
                        "(%d concurrent tabs) …",
                        display,
                        total_pages,
                        self.settings.max_concurrent_pages,
                    )

                    tasks = [
                        self._scrape_single_page(
                            browser_mgr, context, category,
                            page_num, page_sem,
                        )
                        for page_num in remaining
                    ]
                    page_results = await asyncio.gather(
                        *tasks, return_exceptions=True
                    )

                    for page_num, result in zip(remaining, page_results):
                        if isinstance(result, Exception):
                            logger.error(
                                "[%s] Page %d failed: %s",
                                display, page_num, result,
                            )
                        else:
                            all_products.extend(result)

                # ── Step 4: Deduplicate by SKU ───────────────────
                before = len(all_products)
                all_products = self._deduplicate(all_products)
                dupes = before - len(all_products)
                if dupes:
                    logger.info(
                        "[%s] Removed %d cross-page duplicates.", display, dupes
                    )

                # ── Step 4b: Filter excluded brands ─────────────
                all_products = self._filter_excluded_brands(
                    category, all_products,
                )

                # ── Step 5: Limit products for testing ───────────
                if self.settings.max_products_per_category > 0:
                    original = len(all_products)
                    all_products = all_products[
                        : self.settings.max_products_per_category
                    ]
                    logger.info(
                        "[%s] Test mode: limited to %d / %d products.",
                        display, len(all_products), original,
                    )

                # ── Step 6: Export products + track URLs ────────
                self.exporter.export_products(category, all_products)
                logger.info(
                    "[%s] Exported %d products.", display, len(all_products)
                )

                # Extract successfully scraped product URLs
                processed_urls = [
                    product.get("url") for product in all_products
                    if product.get("url")
                ]
                if processed_urls:
                    self.exporter.export_processed_urls(category, processed_urls)
                    logger.info(
                        "[%s] Saved %d processed URLs.", display, len(processed_urls)
                    )

            except Exception as exc:
                logger.error("[%s] Error during scraping: %s", display, exc)
                # Still export whatever we collected before the error
                if all_products:
                    all_products = self._deduplicate(all_products)
                    self.exporter.export_products(category, all_products)
                    logger.info(
                        "[%s] Partial export: %d products saved.",
                        display, len(all_products),
                    )
                raise

            finally:
                await context.close()
                logger.info("[%s] Browser context closed.", display)

            return len(all_products)

    # ----------------------------------------------------------
    # Scrape one page in its own tab (bounded by semaphore)
    # ----------------------------------------------------------
    async def _scrape_single_page(
        self,
        browser_mgr: BrowserManager,
        context,
        category: str,
        page_num: int,
        page_sem: asyncio.Semaphore,
    ) -> List[dict]:
        """
        Open a new tab, navigate to the page URL, scrape all
        product cards, close the tab, and return the products.
        """
        async with page_sem:
            # Stagger tab opens to avoid detection
            await asyncio.sleep(random.uniform(
                self.settings.tab_open_delay,
                self.settings.tab_open_delay + 2.0,
            ))

            display = CATEGORY_NAMES.get(category, category)
            url = self.pagination.get_page_url(category, page_num)
            logger.info("[%s] Tab → page %d: %s", display, page_num, url)

            page = await browser_mgr.new_page(context)
            try:
                await self.navigator.navigate_to_page_url(page, url)
                # Dismiss popup if it appears on this catalog tab
                await self.navigator.dismiss_popup(page)
                scraper = ProductScraper(page, category)
                products = await scraper.scrape_page()
                logger.info(
                    "[%s] Page %d → %d products",
                    display, page_num, len(products),
                )
                return products

            except Exception as exc:
                logger.error(
                    "[%s] Page %d scrape error: %s",
                    display, page_num, exc,
                )
                raise

            finally:
                await page.close()

    # ----------------------------------------------------------
    # Deduplicate products by SKU
    # ----------------------------------------------------------
    # ----------------------------------------------------------
    # Filter out excluded brands for a category
    # ----------------------------------------------------------
    def _filter_excluded_brands(
        self, category: str, products: List[dict],
    ) -> List[dict]:
        """
        Remove products whose brand is in the category's
        exclusion list.  Comparison is case-insensitive.
        """
        excluded: List[str] = []
        if category == "haircare":
            excluded = self.settings.haircare_excluded_brands

        if not excluded:
            return products

        excluded_lower = {b.lower() for b in excluded}
        display = CATEGORY_NAMES.get(category, category)

        filtered: List[dict] = []
        removed = 0
        for product in products:
            brand = product.get("brand", "").strip().lower()
            if brand and brand in excluded_lower:
                removed += 1
                continue
            filtered.append(product)

        if removed:
            logger.info(
                "[%s] Excluded %d products from blocked brands.",
                display, removed,
            )
        return filtered

    @staticmethod
    def _deduplicate(products: List[dict]) -> List[dict]:
        """
        Remove duplicate products by SKU, keeping the first
        occurrence.  Products without a SKU are always kept.
        """
        seen: set = set()
        unique: List[dict] = []
        for product in products:
            sku = product.get("sku", "")
            if sku and sku in seen:
                continue
            if sku:
                seen.add(sku)
            unique.append(product)
        return unique
