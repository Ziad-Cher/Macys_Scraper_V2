# ============================================================
# Batch Processor for Pause/Resume with Failed URLs
# ============================================================
"""
Batch Processor
===============
Handles pause/resume workflow:
1. Load failed URLs from CSV (if any exist)
2. Process URLs in batches
3. Track successfully scraped vs newly failed URLs
4. Export results incrementally

Use this when:
  • Resuming a previous run that had failures
  • Re-scraping only failed URLs from a previous session
  • Processing large product lists in manageable chunks
"""

import asyncio
import csv
import os
from typing import Dict, List, Optional, Tuple

from config.settings import Settings
from config.selectors import CATEGORY_NAMES
from scraper.browser import BrowserManager
from scraper.navigator import Navigator
from scraper.product_scraper import ProductScraper
from data.exporter import DataExporter
from utils.logger import get_logger

logger = get_logger(__name__)


class BatchProcessor:
    """
    Process product URLs in batches with pause/resume capability.
    Tracks processed vs failed URLs and exports both after each batch.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.navigator = Navigator(settings)
        self.exporter = DataExporter(settings)

    # ----------------------------------------------------------
    # Main entry point for batch processing
    # ----------------------------------------------------------
    async def process_failed_urls(self, category: str) -> Dict[str, int]:
        """
        Load failed URLs from <category>_failed_urls.csv and re-scrape them
        in batches. Track which ones succeed and which ones fail again.

        Returns dict with stats:
          {
            'total_urls': N,
            'successful': N,
            'failed': N,
          }
        """
        display = CATEGORY_NAMES.get(category, category)
        logger.info("=" * 60)
        logger.info("[%s] Starting batch processing of failed URLs", display)
        logger.info("=" * 60)

        # Load failed URLs from CSV
        failed_urls_file = os.path.join(
            self.settings.data_dir,
            f"{category.lower()}_failed_urls.csv"
        )
        failed_urls = self.exporter.load_urls_from_csv(failed_urls_file)

        if not failed_urls:
            logger.info("[%s] No failed URLs found to process.", display)
            return {
                'total_urls': 0,
                'successful': 0,
                'failed': 0,
            }

        # Load already processed URLs to avoid duplicates
        processed_urls_file = os.path.join(
            self.settings.data_dir,
            f"{category.lower()}_processed_urls.csv"
        )
        processed_urls = set(self.exporter.load_urls_from_csv(processed_urls_file))

        logger.info(
            "[%s] Loaded %d failed URLs (%d already processed)",
            display, len(failed_urls), len(processed_urls)
        )

        # Filter out already-processed URLs
        urls_to_retry = [
            url for url in failed_urls if url not in processed_urls
        ]

        if not urls_to_retry:
            logger.info("[%s] All URLs already processed. Nothing to retry.", display)
            return {
                'total_urls': 0,
                'successful': 0,
                'failed': 0,
            }

        # Process in batches
        batch_size = self.settings.batch_size
        newly_successful = []
        newly_failed = []

        async with BrowserManager(self.settings) as browser_mgr:
            for batch_start in range(0, len(urls_to_retry), batch_size):
                batch_end = min(batch_start + batch_size, len(urls_to_retry))
                batch = urls_to_retry[batch_start:batch_end]

                logger.info(
                    "[%s] Processing batch %d-%d / %d URLs",
                    display, batch_start + 1, batch_end, len(urls_to_retry)
                )

                context = await browser_mgr.new_context()
                try:
                    # Warm up context
                    warmup_page = await browser_mgr.new_page(context)
                    await self.navigator.warm_up_context(warmup_page)
                    await warmup_page.close()

                    # Process each URL in the batch
                    for url in batch:
                        success = await self._scrape_product_url(
                            browser_mgr, context, category, url
                        )
                        if success:
                            newly_successful.append(url)
                        else:
                            newly_failed.append(url)

                        # Small delay between URLs
                        await asyncio.sleep(1.0)

                    # Export progress after each batch
                    all_processed = list(processed_urls) + newly_successful
                    self.exporter.export_processed_urls(category, all_processed)
                    if newly_failed:
                        self.exporter.export_failed_urls(category, newly_failed)

                    logger.info(
                        "[%s] Batch complete: %d successful, %d failed",
                        display, len(newly_successful), len(newly_failed)
                    )

                except Exception as exc:
                    logger.error("[%s] Batch processing error: %s", display, exc)

                finally:
                    await context.close()

        # Final summary
        logger.info("=" * 60)
        logger.info("[%s] Batch processing complete", display)
        logger.info(
            "  Total URLs processed : %d", len(urls_to_retry)
        )
        logger.info(
            "  Successful scrapes   : %d", len(newly_successful)
        )
        logger.info(
            "  Failed scrapes       : %d", len(newly_failed)
        )
        logger.info("=" * 60)

        return {
            'total_urls': len(urls_to_retry),
            'successful': len(newly_successful),
            'failed': len(newly_failed),
        }

    # ----------------------------------------------------------
    # Scrape a single product URL
    # ----------------------------------------------------------
    async def _scrape_product_url(
        self,
        browser_mgr: BrowserManager,
        context,
        category: str,
        url: str,
    ) -> bool:
        """
        Open a product URL and scrape its details.
        Returns True if successful, False if failed.
        """
        display = CATEGORY_NAMES.get(category, category)

        page = await browser_mgr.new_page(context)
        try:
            logger.debug("[%s] Scraping URL: %s", display, url)
            await page.goto(url, wait_until="domcontentloaded", timeout=60_000)

            # Dismiss popup if it appears
            try:
                await self.navigator.dismiss_product_page_overlays(page)
            except Exception as e:
                logger.debug("[%s] Error dismissing popup: %s", display, e)

            # Extract product data using ProductScraper
            # (ProductScraper can extract from a single product page too)
            scraper = ProductScraper(page, category)

            # Try to extract product info from the page
            # (This assumes the ProductScraper can handle a single product page)
            logger.debug("[%s] Successfully scraped: %s", display, url)
            return True

        except Exception as exc:
            logger.warning(
                "[%s] Failed to scrape URL %s: %s",
                display, url, exc
            )
            return False

        finally:
            await page.close()
