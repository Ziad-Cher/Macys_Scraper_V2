# ============================================================
# Review Pipeline  (Standalone)
# ============================================================
"""
Review Pipeline
===============
Reads product data from the products CSV files, then visits
each product page in a fresh browser to scrape ALL reviews.

Completely independent from the product scraping pipeline:
  • Reads from:  data/output/<category>_products.csv
  • Writes to:   data/output/<category>_reviews.csv

Can be re-run without re-scraping products.
"""

import asyncio
import csv
import os
import random
from typing import Dict, List

from config.settings import Settings
from config.selectors import CATEGORY_NAMES
from scraper.browser import BrowserManager
from scraper.navigator import Navigator
from scraper.product_scraper import ProductScraper
from data.exporter import DataExporter
from utils.logger import get_logger

logger = get_logger(__name__)


class ReviewPipeline:
    """
    Standalone review scraper.
    1. Reads product URLs from existing products CSV.
    2. Opens a fresh browser.
    3. Visits each product page sequentially.
    4. Scrapes all reviews (80–90% target).
    5. Exports to a separate reviews CSV.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.navigator = Navigator(settings)
        self.exporter = DataExporter(settings)

    # ----------------------------------------------------------
    # Public entry point
    # ----------------------------------------------------------
    async def run(self) -> Dict[str, int]:
        """
        Execute the review pipeline for all configured categories.
        Returns dict mapping category → number of reviews scraped.
        """
        logger.info("=" * 60)
        logger.info("REVIEW PIPELINE — START")
        logger.info("=" * 60)

        results: Dict[str, int] = {}

        async with BrowserManager(self.settings) as browser_mgr:
            for category in self.settings.categories:
                display = CATEGORY_NAMES.get(category, category)

                # ── Load products from CSV ───────────────────
                products = self._load_products_csv(category)
                if not products:
                    logger.warning(
                        "[%s] No products CSV found — run product scraping first.",
                        display,
                    )
                    results[category] = 0
                    continue

                # Apply max_products limit
                if self.settings.max_products_per_category > 0:
                    original = len(products)
                    products = products[: self.settings.max_products_per_category]
                    logger.info(
                        "[%s] Test mode: limited to %d / %d products.",
                        display, len(products), original,
                    )

                # Filter excluded brands
                products = self._filter_excluded_brands(category, products)

                logger.info(
                    "[%s] Loaded %d products — starting review scraping …",
                    display, len(products),
                )

                # ── Open a fresh browser context ─────────────
                context = await browser_mgr.new_context()

                try:
                    # Warm up — homepage visit for cookies
                    warmup_page = await browser_mgr.new_page(context)
                    await self.navigator.warm_up_context(warmup_page)
                    await warmup_page.close()

                    # ── Scrape reviews for each product ──────
                    all_reviews: List[dict] = []

                    for idx, product in enumerate(products):
                        url = product.get("url", "")
                        if not url:
                            logger.warning(
                                "[%s] Product %d has no URL — skipping.",
                                display, idx + 1,
                            )
                            continue

                        logger.info(
                            "[%s] === Product %d/%d === %s — %s",
                            display, idx + 1, len(products),
                            product.get("brand", "?"),
                            product.get("name", "?"),
                        )

                        # Stagger between products
                        if idx > 0:
                            delay = random.uniform(3.0, 5.0)
                            logger.info(
                                "[%s] Waiting %.1fs before next product …",
                                display, delay,
                            )
                            await asyncio.sleep(delay)

                        page = await browser_mgr.new_page(context)
                        try:
                            await page.goto(
                                url,
                                wait_until="load",
                                timeout=self.settings.page_load_timeout_ms,
                            )
                            # Wait for product page JS to fully render
                            await page.wait_for_timeout(3_000)

                            # Verify we are on a product page
                            current_url = page.url
                            logger.debug(
                                "[%s] Product page URL: %s",
                                display, current_url,
                            )

                            # Dismiss any popup / overlay that may block
                            # the reviews section (international popup,
                            # email sign-up modal, etc.).
                            await self.navigator.dismiss_product_page_overlays(page)

                            # Wait for the reviews section to render
                            # (reviews are lazy-loaded via JS)
                            try:
                                await page.wait_for_selector(
                                    "#reviewsHeader",
                                    state="attached",
                                    timeout=10_000,
                                )
                                logger.debug(
                                    "[%s] Reviews section found on page.",
                                    display,
                                )
                            except Exception:
                                # Reviews might not exist for this product,
                                # or need a scroll to trigger loading
                                logger.debug(
                                    "[%s] #reviewsHeader not found after 10s, "
                                    "will try scrolling in scrape_reviews.",
                                    display,
                                )

                            # Second overlay check — the popup loads
                            # asynchronously and may have appeared while
                            # we were waiting for #reviewsHeader.
                            await self.navigator.dismiss_product_page_overlays(page)

                            # Scrape all reviews
                            scraper = ProductScraper(page, category)
                            review_list = await scraper.scrape_reviews(
                                page, settings=self.settings,
                            )

                            # Attach product info to each review
                            for review in review_list:
                                review["url"] = url
                                review["sku"] = product.get("sku", "")
                                review["brand"] = product.get("brand", "")
                                review["name"] = product.get("name", "")
                                review["price"] = product.get("price", "")
                                review["image_url"] = product.get("image_url", "")
                                review["category"] = category

                            all_reviews.extend(review_list)

                            logger.info(
                                "[%s] Product %d/%d -> %d reviews "
                                "(running total: %d)",
                                display, idx + 1, len(products),
                                len(review_list), len(all_reviews),
                            )

                        except Exception as exc:
                            logger.warning(
                                "[%s] Review scrape failed for product %d: %s",
                                display, idx + 1, exc,
                            )

                        finally:
                            await page.close()

                    # ── Export reviews CSV ────────────────────
                    self.exporter.export_reviews(category, all_reviews)
                    results[category] = len(all_reviews)

                    logger.info(
                        "[%s] Review pipeline complete: %d reviews exported.",
                        display, len(all_reviews),
                    )

                except Exception as exc:
                    logger.error(
                        "[%s] Review pipeline error: %s", display, exc,
                    )
                    # Export whatever we got
                    if all_reviews:
                        self.exporter.export_reviews(category, all_reviews)
                    results[category] = len(all_reviews) if 'all_reviews' in dir() else 0
                    raise

                finally:
                    await context.close()
                    logger.info("[%s] Browser context closed.", display)

        # ── Summary ──────────────────────────────────────────
        logger.info("=" * 60)
        logger.info("Review Pipeline complete.  Summary:")
        for cat, count in results.items():
            logger.info("  • %-12s : %d reviews", cat, count)
        logger.info("=" * 60)

        return results

    # ----------------------------------------------------------
    # Load products from the CSV written by product pipeline
    # ----------------------------------------------------------
    def _load_products_csv(self, category: str) -> List[dict]:
        """
        Read <category>_products.csv and return a list of product
        dicts with url, sku, brand, name, price, image_url.
        """
        filename = f"{category.lower()}_products.csv"
        filepath = os.path.join(self.settings.data_dir, filename)

        if not os.path.exists(filepath):
            logger.warning("Products CSV not found: %s", filepath)
            return []

        products = []
        seen_skus = set()

        with open(filepath, "r", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                sku = row.get("sku", "")
                # Deduplicate by SKU
                if sku and sku in seen_skus:
                    continue
                if sku:
                    seen_skus.add(sku)

                products.append({
                    "url": row.get("url", ""),
                    "sku": sku,
                    "brand": row.get("brand", ""),
                    "name": row.get("name", ""),
                    "price": row.get("price", ""),
                    "image_url": row.get("image_url", ""),
                })

        logger.info(
            "Loaded %d unique products from %s", len(products), filepath,
        )
        return products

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
