# ============================================================
# Data Exporter
# ============================================================
# Writes scraped data to CSV files.
#
# Output structure (inside data/output/):
#   Products:  fragrance_products.csv, skincare_products.csv, …
#   Reviews:   fragrance_reviews.csv,  skincare_reviews.csv, …
#
# Product CSV columns:
#   id, url, sku, brand, name, price, image_url
#
# Review CSV columns:
#   id, url, sku, brand, name, price, image_url,
#   review_title, review_body, review_rating, review_date,
#   recommendation, badge, syndication_source, review_images
# ============================================================

import csv
import os
from typing import Dict, List, Optional

from config.settings import Settings
from utils.logger import get_logger

logger = get_logger(__name__)

# ----------------------------------------------------------
# Column definitions
# ----------------------------------------------------------
PRODUCT_COLUMNS = [
    "id",
    "url",
    "sku",
    "brand",
    "name",
    "price",
    "image_url",
]

REVIEW_COLUMNS = [
    "id",
    "url",
    "sku",
    "brand",
    "name",
    "price",
    "image_url",
    "review_title",
    "review_body",
    "review_rating",
    "review_date",
    "recommendation",
    "badge",
    "syndication_source",
    "review_images",
]


class DataExporter:
    """
    Writes product and review data to separate CSV files.
    """

    def __init__(self, settings: Settings):
        self.output_dir = settings.data_dir
        os.makedirs(self.output_dir, exist_ok=True)

    # ----------------------------------------------------------
    # Export products (no review data)
    # ----------------------------------------------------------
    def export_products(
        self,
        category: str,
        products: List[Dict[str, Optional[str]]],
    ) -> str:
        """
        Write products to <category>_products.csv.
        One row per product, no review columns.
        Returns the absolute path of the written file.
        """
        filename = f"{category.lower()}_products.csv"
        filepath = os.path.join(self.output_dir, filename)

        logger.info("Writing %d products -> %s", len(products), filepath)

        with open(filepath, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=PRODUCT_COLUMNS)
            writer.writeheader()

            for row_id, product in enumerate(products, start=1):
                row = {
                    "id": row_id,
                    "url": product.get("url", ""),
                    "sku": product.get("sku", ""),
                    "brand": product.get("brand", ""),
                    "name": product.get("name", ""),
                    "price": product.get("price", ""),
                    "image_url": product.get("image_url", ""),
                }
                writer.writerow(row)

        logger.info("Products CSV saved: %s", filepath)
        return filepath

    # ----------------------------------------------------------
    # Export reviews (with product info per row)
    # ----------------------------------------------------------
    def export_reviews(
        self,
        category: str,
        reviews: List[Dict[str, Optional[str]]],
    ) -> str:
        """
        Write reviews to <category>_reviews.csv.
        One row per review, product info duplicated.
        Returns the absolute path of the written file.
        """
        filename = f"{category.lower()}_reviews.csv"
        filepath = os.path.join(self.output_dir, filename)

        logger.info("Writing %d reviews -> %s", len(reviews), filepath)

        with open(filepath, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=REVIEW_COLUMNS)
            writer.writeheader()

            for row_id, review in enumerate(reviews, start=1):
                row = {
                    "id": row_id,
                    "url": review.get("url", ""),
                    "sku": review.get("sku", ""),
                    "brand": review.get("brand", ""),
                    "name": review.get("name", ""),
                    "price": review.get("price", ""),
                    "image_url": review.get("image_url", ""),
                    "review_title": review.get("review_title", ""),
                    "review_body": review.get("review_body", ""),
                    "review_rating": review.get("review_rating", ""),
                    "review_date": review.get("review_date", ""),
                    "recommendation": review.get("recommendation", "no"),
                    "badge": review.get("badge", "none"),
                    "syndication_source": review.get("syndication_source", "none"),
                    "review_images": review.get("review_images", "none"),
                }
                writer.writerow(row)

        logger.info("Reviews CSV saved: %s", filepath)
        return filepath

