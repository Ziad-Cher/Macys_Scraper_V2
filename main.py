# ============================================================
# Main Entry Point
# ============================================================
# How to run:
#   python main.py                              ← both phases (products + reviews)
#   python main.py --products                   ← scrape products only
#   python main.py --reviews                    ← scrape reviews only (reads products CSV)
#   python main.py --headless                   ← run in headless mode
#   python main.py --resume-failed              ← re-scrape only failed URLs
#   python main.py --batch-size 20              ← customize batch size (default: 10)
#
# This file:
#   1. Parses CLI arguments (optional overrides)
#   2. Initialises logging
#   3. Builds a Settings object
#   4. Kicks off the appropriate pipeline(s)
# ============================================================

import argparse
import asyncio
import sys

from config.settings import Settings
from scraper.pipeline import ScrapingPipeline
from scraper.review_pipeline import ReviewPipeline
from utils.logger import setup_logging, get_logger


# ----------------------------------------------------------
# CLI argument parser
# ----------------------------------------------------------
def parse_args() -> argparse.Namespace:
    """
    Define and parse command-line arguments.
    Every flag has a sensible default so the script can run
    with zero arguments.
    """
    parser = argparse.ArgumentParser(
        description="Macy's Beauty Product Scraper",
    )

    parser.add_argument(
        "--url",
        type=str,
        default="https://www.macys.com",
        help="Base URL of the Macy's website (default: https://www.macys.com)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        default=False,
        help="Run the browser in headless mode (no GUI window)",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=2,
        help="Max number of categories scraped in parallel (default: 2)",
    )
    parser.add_argument(
        "--min-delay",
        type=float,
        default=1.0,
        help="Minimum delay between requests in seconds (default: 1.0)",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=3.0,
        help="Maximum delay between requests in seconds (default: 3.0)",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    parser.add_argument(
        "--max-products",
        type=int,
        default=0,
        help="Max products per category to scrape reviews for (0 = all, default: 0)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=0,
        help="Max listing pages per category (0 = all, default: 0)",
    )
    parser.add_argument(
        "--products",
        action="store_true",
        default=False,
        help="Run product scraping phase only",
    )
    parser.add_argument(
        "--reviews",
        action="store_true",
        default=False,
        help="Run review scraping phase only (reads from products CSV)",
    )
    parser.add_argument(
        "--resume-failed",
        action="store_true",
        default=False,
        help="Resume scraping only failed URLs from a previous run",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Number of products per batch for pause/resume (default: 10)",
    )

    return parser.parse_args()


# ----------------------------------------------------------
# Async main
# ----------------------------------------------------------
async def async_main() -> None:
    """Build settings from CLI args and run the pipeline."""

    args = parse_args()

    # --- Initialise logging first ---
    setup_logging(level=args.log_level)
    logger = get_logger(__name__)

    # --- Build settings from defaults + CLI overrides ---
    # Start with default Settings, then override only what CLI provides
    defaults = Settings()
    settings = Settings(
        base_url=args.url,
        headless=args.headless,
        max_concurrent_categories=args.concurrency,
        min_delay_seconds=args.min_delay,
        max_delay_seconds=args.max_delay,
        log_level=args.log_level,
        max_products_per_category=(
            args.max_products if args.max_products > 0
            else defaults.max_products_per_category
        ),
        max_pages_per_category=(
            args.max_pages if args.max_pages > 0
            else defaults.max_pages_per_category
        ),
    )

    logger.info("Configuration:")
    logger.info("  Base URL      : %s", settings.base_url)
    logger.info("  Headless      : %s", settings.headless)
    logger.info("  Concurrency   : %d", settings.max_concurrent_categories)
    logger.info("  Delay range   : %.1f – %.1f s", settings.min_delay_seconds, settings.max_delay_seconds)
    logger.info("  Max pages/cat : %s", settings.max_pages_per_category or "all")
    logger.info("  Max prods/cat : %s", settings.max_products_per_category or "all")
    logger.info("  Output dir    : %s", settings.data_dir)
    logger.info("  Batch size    : %d", args.batch_size)

    # Update settings with batch size
    settings.batch_size = args.batch_size

    # --- Handle resume-failed mode ---
    if args.resume_failed:
        logger.info("=" * 60)
        logger.info("Mode: RESUME FAILED URLS")
        logger.info("=" * 60)
        from scraper.batch_processor import BatchProcessor
        
        batch_processor = BatchProcessor(settings)
        for category in settings.categories:
            resume_results = await batch_processor.process_failed_urls(category)
            logger.info(
                "Resume results for %s: %d successful, %d still failed",
                category,
                resume_results.get('successful', 0),
                resume_results.get('failed', 0),
            )
        return

    # --- Determine which phases to run ---
    # If neither flag is set, run both phases
    run_products = args.products or (not args.products and not args.reviews)
    run_reviews = args.reviews or (not args.products and not args.reviews)

    # --- Phase 1: Product scraping ---
    if run_products:
        logger.info("=" * 60)
        logger.info("Phase: PRODUCT SCRAPING")
        logger.info("=" * 60)
        pipeline = ScrapingPipeline(settings)
        results = await pipeline.run()

        total = sum(results.values())
        if total == 0:
            logger.warning("No products were scraped. Check selectors & network.")
            if not run_reviews:
                sys.exit(1)
        else:
            logger.info("Product scraping done! %d total products.", total)

    # --- Phase 2: Review scraping ---
    if run_reviews:
        logger.info("=" * 60)
        logger.info("Phase: REVIEW SCRAPING")
        logger.info("=" * 60)
        review_pipeline = ReviewPipeline(settings)
        review_results = await review_pipeline.run()

        total_reviews = sum(review_results.values())
        if total_reviews == 0:
            logger.warning("No reviews were scraped.")
        else:
            logger.info("Review scraping done! %d total reviews.", total_reviews)


# ----------------------------------------------------------
# Script entry point
# ----------------------------------------------------------
if __name__ == "__main__":
    asyncio.run(async_main())
