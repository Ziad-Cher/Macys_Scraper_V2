# ============================================================
# Scraper Package Initializer
# Makes scraper/ a Python package
# ============================================================

from scraper.browser import BrowserManager
from scraper.navigator import Navigator
from scraper.product_scraper import ProductScraper
from scraper.pagination import PaginationHandler
from scraper.pipeline import ScrapingPipeline
