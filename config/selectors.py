"""
Selector Configuration for Macy's Web Scraper
==============================================

Built from real Macy's DOM inspection (Feb 2026).

STRATEGY:
  We avoid auto-generated attributes (data-v-XXXXXX, css-XXXXX).
  Instead we rely on:
    1. Element IDs (#intl-cta)                  → most stable
    2. Text-based selectors                     → tied to business logic
    3. Semantic/structural class names           → .product-brand, .product-name
    4. ARIA labels                              → aria-label patterns
    5. href URL patterns                        → structural, not cosmetic
    6. Regex extraction from URLs               → for SKU/ID

  NEVER rely on:
    - data-v-XXXXXXXX attributes (Vue scoped — change every build)
    - Auto-generated class hashes
"""


# =============================================================================
# HOMEPAGE & INITIAL POPUP
# =============================================================================
# The international shipping popup that appears on first visit.
# The button has a stable id="intl-cta".
POPUP = {
    # The popup button has id="intl-cta" — this is the most reliable selector
    "continue_shopping_button": "#intl-cta",
}


# Mapping of category keys to display names (used in filenames, logging)
CATEGORY_NAMES = {
    "fragrance": "Fragrance",
    "skincare":  "Skin Care",
    "makeup":    "Makeup",
    "haircare":  "Hair Care",
}


# =============================================================================
# BRAND SHOWCASE / SPONSORED SECTIONS TO EXCLUDE
# =============================================================================
# Macy's injects sponsored "brand showcase" carousels (powered by Criteo)
# into category pages. These contain product cards with the EXACT SAME
# div.product-thumbnail-container structure as the real catalog grid.
#
# Identifying marks (from real DOM):
#   - Wrapper:  <div class="brand-showcase monetization-brand">
#   - Media:    <div class="brand-showcase-media monetization-brand-media">
#   - Carousel: <div class="brand-showcase-carousel monetization-brand-carousel">
#   - Label:    <div class="brand-showcase-label monetization-brand-label"> Sponsored </div>
#   - Images hosted on retailmedia-static.criteo.com (ad CDN)
#
# We detect these containers and SKIP any product card that lives inside them.
BRAND_SHOWCASE = {
    # CSS selectors that identify showcase/sponsored wrapper elements.
    # If a product card's ancestor matches ANY of these, it's sponsored → skip.
    "container_selectors": [
        ".brand-showcase",
        ".monetization-brand",
        ".brand-showcase-carousel",
        ".monetization-brand-carousel",
    ],

    # The "Sponsored" label element (useful for logging / debug detection)
    "sponsored_label": ".brand-showcase-label, .monetization-brand-label",
}


# =============================================================================
# PRODUCT CATALOG / LISTING PAGE
# =============================================================================
# The product grid uses .product-thumbnail-container as the card wrapper.
# This is a semantic class name (describes what the element IS, not how it looks).
PRODUCT_LISTING = {
    # -------------------------------------------------------------------------
    # CATALOG CONTAINER
    # The main product grid section on the category page.
    # We scope product card queries INSIDE this container to avoid
    # picking up cards from promotional carousels, "trending" sections,
    # or "you might also like" blocks that sit outside the catalog.
    #
    # On Macy's, the main catalog grid lives inside a <ul class="items">
    # or a container identified by id="mainContentContainer" or similar.
    # We use the items list as primary, with fallbacks.
    # -------------------------------------------------------------------------
    "catalog_container": "ul.items, #mainContentContainer",

    # -------------------------------------------------------------------------
    # PRODUCT CARD (scoped inside catalog_container)
    # Each card has a unique id: id="product-thumbnail-{SKU}"
    # Using this pattern ensures we only ever get one element per product.
    # -------------------------------------------------------------------------
    "product_card": "div.product-thumbnail-container",
}


# =============================================================================
# PRODUCT CARD — INDIVIDUAL FIELDS
# =============================================================================
# All selectors below are RELATIVE to a single product card element.
# They use semantic class names that describe the content, not the styling.
PRODUCT_FIELDS = {
    # -------------------------------------------------------------------------
    # PRODUCT IMAGE
    # The main product image is inside a slideshow. The currently visible slide
    # has class "active". Inside it: <img class="picture-image">
    # We grab the first loaded/visible image as the primary product image.
    # Fallback: any img.picture-image with a src attribute.
    # -------------------------------------------------------------------------
    "image": "li.active img.picture-image[src], img.picture-image[src]",

    # -------------------------------------------------------------------------
    # BRAND NAME
    # From HTML: <div class="product-brand heavy"> Valentino</div>
    # The class "product-brand" is semantic and stable.
    # -------------------------------------------------------------------------
    "brand": "div.product-brand",

    # -------------------------------------------------------------------------
    # PRODUCT NAME / TITLE
    # From HTML: <h3 class="product-name ...">
    # The class "product-name" is semantic. The <h3> tag adds extra stability.
    # -------------------------------------------------------------------------
    "name": "h3.product-name",

    # -------------------------------------------------------------------------
    # PRICE
    # From HTML: <span class="price-reg ..."><span>$50.00</span></span>
    # "price-reg" is the regular/current price container.
    # We grab the inner text which contains the dollar amount.
    # -------------------------------------------------------------------------
    "price": "span.price-reg",

    # -------------------------------------------------------------------------
    # PRODUCT URL (href to product detail page)
    # From HTML: <a href="/shop/product/valentino-3-pc...?ID=23189368">
    # All product links contain "/shop/product/" in the href.
    # We use the first <a> with this pattern inside the card.
    # -------------------------------------------------------------------------
    "product_url": "a[href*='/shop/product/']",

    # -------------------------------------------------------------------------
    # SKU / PRODUCT ID
    # Extracted from the product URL query parameter: ?ID=23189368
    # This is NOT a DOM selector — it's a regex pattern applied to the href.
    # The scraper will parse this from the product_url href.
    # -------------------------------------------------------------------------
    "sku_regex": r"[?&]ID=(\d+)",
}


# =============================================================================
# PAGE DETECTION — Total page count
# =============================================================================
# Used to detect the total number of pages in the pagination bar.
# On Macy's, the pagination shows page number buttons with aria-labels
# like "Page 1, Button", "Page 2, Button", etc.  The highest visible
# page number tells us the total.
PAGE_DETECTION = {
    # All page number links/buttons in the pagination bar
    # (excludes the prev/next chevron arrows)
    "page_number_links": "a[aria-label*='Page'][aria-label*='Button']",

    # Product count text (fallback for detecting total items)
    "product_count": ".product-count, .items-of-display",
}


# =============================================================================
# REVIEW FIELDS — Extracted from a product's detail page
# =============================================================================
# Built from real Macy's review DOM (Feb 2026).
# Reviews live inside <div id="review-list-item-{id}"> containers.
# The first review has is-first-review="true".
#
# All selectors below are RELATIVE to a single review container, except
# review_item and reviews_section which are page-level.
#
# NEVER rely on data-v-XXXXXXXX attributes (Vue scoped — change every build).
REVIEW_FIELDS = {
    # -------------------------------------------------------------------------
    # REVIEWS SECTION — anchor to scroll to before scraping
    # -------------------------------------------------------------------------
    "reviews_section": "#reviewsHeader, .review-comment-wrapper, span.h5.margin-right-xs",

    # -------------------------------------------------------------------------
    # REVIEW COUNT
    # Variant A: <p id="reviewsHeader">701 reviews<span>sorted by Newest</span></p>
    # Variant B: <span class="h5 margin-right-xs">12 reviews</span>
    # Use the first one found; extract the number from text content.
    # -------------------------------------------------------------------------
    "review_count": "#reviewsHeader",
    "review_count_fallback": "span.h5.margin-right-xs",

    # -------------------------------------------------------------------------
    # REVIEW CONTAINER (page-level)
    # Each individual review is wrapped in a <div> whose id follows the
    # pattern "review-list-item-XXXXXXX".
    # The first review has is-first-review="true".
    # -------------------------------------------------------------------------
    "review_item": "div[id^='review-list-item-']",
    "first_review": "div[is-first-review='true']",
    "second_review": "div[is-first-review='false']",

    # -------------------------------------------------------------------------
    # MORE REVIEWS BUTTON
    # <button class="button secondary reviews-toggle ...">More reviews</button>
    # Click this to reveal hidden reviews on the current page.
    # -------------------------------------------------------------------------
    "more_reviews_button": "button.reviews-toggle",

    # -------------------------------------------------------------------------
    # REVIEW PAGINATION — Go forward button
    # <button class="pagination-next" aria-label="Go forward to page 2 of 25">
    # Click to load the next page of reviews (reviews reload in-place).
    # aria-label filter avoids hitting carousel/other pagination buttons.
    # -------------------------------------------------------------------------
    "go_forward_button": 'button.pagination-next[aria-label*="Go forward to page"]',

    # -------------------------------------------------------------------------
    # REVIEW TITLE
    # <h4 class="h3 review-title margin-bottom-xxs large">Title</h4>
    # -------------------------------------------------------------------------
    "review_title": "h4.review-title",

    # -------------------------------------------------------------------------
    # REVIEW BODY
    # <p class="review-comment-text body">Text...</p>
    # -------------------------------------------------------------------------
    "review_body": "p.review-comment-text",

    # -------------------------------------------------------------------------
    # REVIEW RATING
    # Stars are <use href="#star-filled"> inside the review's SVG.
    # Count star-filled for full stars, star-half for half stars.
    # -------------------------------------------------------------------------
    "star_filled": "use[href='#star-filled']",
    "star_half": "use[href='#star-half']",

    # -------------------------------------------------------------------------
    # REVIEW DATE
    # <span class="margin-right-xxs">14 days ago</span>
    # The date span sits next to the username div.
    # -------------------------------------------------------------------------
    "review_date": "span.margin-right-xxs",

    # -------------------------------------------------------------------------
    # RECOMMENDATION
    # <p class="heavy margin-bottom-xs ..."> Recommends this product</p>
    # If present → "yes", otherwise → "no".
    # -------------------------------------------------------------------------
    "recommendation": "p.heavy.margin-bottom-xs",

    # -------------------------------------------------------------------------
    # BADGE
    # <span class="badge ...">Incentivized review ...</span>
    # If present → extract text, otherwise → "none".
    # -------------------------------------------------------------------------
    "badge": "span.badge",

    # -------------------------------------------------------------------------
    # SYNDICATION SOURCE
    # <p class="small syndicated-text">Customer review from makeupforever.com</p>
    # Extract website name after "from", otherwise → "none".
    # -------------------------------------------------------------------------
    "syndication_source": "p.syndicated-text",

    # -------------------------------------------------------------------------
    # REVIEW IMAGES
    # <img class="uploaded-image" src="https://photos-us.bazaarvoice.com/...">
    # Grab first image src, otherwise → "none".
    # -------------------------------------------------------------------------
    "review_images": "img.uploaded-image",
}


# =============================================================================
# HELPER: SELECTOR BUILDER UTILITIES
# =============================================================================
def by_text(text: str, tag: str = "*") -> str:
    """Build Playwright text selector for exact match."""
    return f"{tag}:text('{text}')"


def by_text_contains(text: str, tag: str = "*") -> str:
    """Build Playwright text selector for partial/contains match."""
    return f"{tag}:has-text('{text}')"


def by_aria_label(label: str, tag: str = "a") -> str:
    """Build selector from aria-label (exact)."""
    return f'{tag}[aria-label="{label}"]'


def by_aria_label_contains(label_part: str, tag: str = "a") -> str:
    """Build selector from aria-label (partial match)."""
    return f'{tag}[aria-label*="{label_part}"]'


def by_href_contains(pattern: str) -> str:
    """Build selector matching href substring."""
    return f'a[href*="{pattern}"]'
