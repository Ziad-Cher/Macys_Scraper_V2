# ============================================================
# Config Package Initializer
# Makes config/ a Python package and exposes key objects
# ============================================================

from config.settings import Settings
from config.selectors import (
    POPUP,
    CATEGORY_NAMES,
    PRODUCT_LISTING,
    PRODUCT_FIELDS,
    BRAND_SHOWCASE,
    PAGE_DETECTION,
    REVIEW_FIELDS,
)
