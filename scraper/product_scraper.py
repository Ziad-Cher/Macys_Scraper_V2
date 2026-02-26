# ============================================================
# Product Scraper
# ============================================================
# Extracts product data from a single catalog page:
#   • Image URL
#   • Brand name
#   • Product name
#   • Price
#   • Product page URL
#   • SKU / Product ID
#
# Works on the currently loaded page – assumes the catalog
# is already visible (Navigator took care of that).
# ============================================================
"""
Product Scraper
===============
Extracts product data from individual product cards on a Macy's category page.
Uses selectors from config/selectors.py — all designed to survive DOM changes.
"""

import re
from playwright.async_api import Page, Locator
from config.selectors import PRODUCT_LISTING, PRODUCT_FIELDS, BRAND_SHOWCASE, REVIEW_FIELDS
from utils.logger import get_logger

logger = get_logger(__name__)


class ProductScraper:
    """Scrapes product information from all product cards on the current page."""

    def __init__(self, page: Page, category: str):
        self.page = page
        self.category = category
        # Track seen SKUs to avoid duplicates across sections
        self._seen_skus: set[str] = set()

    # =========================================================================
    # MAIN ENTRY POINT: Scrape all product cards on the current page
    # =========================================================================
    async def scrape_page(self) -> list[dict]:
        """
        Find the main catalog container first, then extract product
        cards ONLY from within it.  Deduplicates by SKU.
        Returns a list of unique product dictionaries.
        """
        products = []

        # --- Step 1: Locate the main catalog container ---
        # This scopes our search to the actual product grid,
        # ignoring promo carousels and "you might also like" sections.
        container_selector = PRODUCT_LISTING["catalog_container"]
        card_selector = PRODUCT_LISTING["product_card"]

        # Try each container selector (comma-separated fallbacks)
        catalog = None
        for container_part in container_selector.split(", "):
            locator = self.page.locator(container_part.strip())
            count = await locator.count()
            if count > 0:
                catalog = locator.first
                logger.info(
                    f"[{self.category}] Found catalog container: '{container_part.strip()}'"
                )
                break

        # If no catalog container found, fall back to page-wide search
        if catalog is None:
            logger.warning(
                f"[{self.category}] No catalog container found, "
                f"falling back to page-wide card search"
            )
            catalog = self.page

        # --- Step 2: Find product cards INSIDE the catalog ---
        cards: list[Locator] = await catalog.locator(card_selector).all()
        logger.info(f"[{self.category}] Found {len(cards)} product cards in catalog")

        # --- Step 3: Extract data + filter showcase + deduplicate by SKU ---
        showcase_skipped = 0
        dup_skipped = 0
        for index, card in enumerate(cards):
            try:
                # Skip cards inside sponsored brand showcase carousels
                if await self._is_in_brand_showcase(card):
                    showcase_skipped += 1
                    logger.debug(
                        f"[{self.category}] Card #{index}: inside brand showcase, skipping"
                    )
                    continue

                product = await self._extract_product_data(card, index)
                if product is None:
                    continue

                # Deduplicate: skip if we've already seen this SKU
                sku = product.get("sku", "")
                if sku and sku in self._seen_skus:
                    dup_skipped += 1
                    logger.debug(
                        f"[{self.category}] Skipping duplicate SKU {sku}"
                    )
                    continue
                if sku:
                    self._seen_skus.add(sku)

                products.append(product)
            except Exception as e:
                logger.warning(
                    f"[{self.category}] Failed to extract card #{index}: {e}"
                )
                continue

        logger.info(
            f"[{self.category}] Extracted {len(products)} unique products "
            f"(skipped {showcase_skipped} sponsored, {dup_skipped} duplicates "
            f"from {len(cards)} total cards)"
        )
        return products

    # =========================================================================
    # BRAND SHOWCASE DETECTION
    # =========================================================================
    async def _is_in_brand_showcase(self, card: Locator) -> bool:
        """
        Check if a product card lives inside a sponsored brand showcase.
        Uses JS element.closest() to walk up the DOM and look for any
        ancestor matching the showcase container selectors.
        """
        selectors = BRAND_SHOWCASE["container_selectors"]
        # Build a single CSS selector string: ".brand-showcase, .monetization-brand, ..."
        combined = ", ".join(selectors)
        try:
            result = await card.evaluate(
                f"el => el.closest('{combined}') !== null"
            )
            return bool(result)
        except Exception:
            # If evaluation fails (e.g. card detached), treat as non-showcase
            return False

    # =========================================================================
    # EXTRACT DATA FROM A SINGLE PRODUCT CARD
    # =========================================================================
    async def _extract_product_data(self, card: Locator, index: int) -> dict | None:
        """
        Extract all fields from a single product card element.
        All selectors are scoped (relative) to the card locator.
        """
        product = {"category": self.category}

        # --- PRODUCT URL ---
        # Find the first <a> whose href contains "/shop/product/"
        url_locator = card.locator(PRODUCT_FIELDS["product_url"]).first
        href = await url_locator.get_attribute("href")
        if href:
            # Build absolute URL if needed
            if href.startswith("/"):
                href = f"https://www.macys.com{href}"
            product["url"] = href
        else:
            logger.warning(f"[{self.category}] Card #{index}: No URL found, skipping")
            return None

        # --- SKU / PRODUCT ID ---
        # Extract from the URL using regex: ?ID=23189368
        sku_match = re.search(PRODUCT_FIELDS["sku_regex"], product.get("url", ""))
        product["sku"] = sku_match.group(1) if sku_match else ""

        # --- BRAND NAME ---
        # <div class="product-brand"> Valentino</div>
        brand_locator = card.locator(PRODUCT_FIELDS["brand"]).first
        brand_text = await self._safe_text(brand_locator)
        product["brand"] = brand_text.strip() if brand_text else ""

        # --- PRODUCT NAME ---
        # <h3 class="product-name">...</h3>
        name_locator = card.locator(PRODUCT_FIELDS["name"]).first
        name_text = await self._safe_text(name_locator)
        product["name"] = name_text.strip() if name_text else ""

        # --- PRICE ---
        # <span class="price-reg"><span>$50.00</span></span>
        price_locator = card.locator(PRODUCT_FIELDS["price"]).first
        price_text = await self._safe_text(price_locator)
        product["price"] = self._clean_price(price_text) if price_text else ""

        # --- PRODUCT IMAGE URL ---
        # Prefer the active slide image, fallback to any img with src
        image_selector = PRODUCT_FIELDS["image"]
        # Try the first selector (active slide image)
        for selector_part in image_selector.split(", "):
            img_locator = card.locator(selector_part.strip()).first
            img_src = await self._safe_attribute(img_locator, "src")
            if img_src:
                product["image_url"] = img_src
                break
        else:
            # Final fallback: grab data-src from any product image (lazy-loaded)
            fallback_img = card.locator("img.picture-image").first
            product["image_url"] = await self._safe_attribute(fallback_img, "data-src") or ""

        logger.debug(
            f"[{self.category}] Card #{index}: {product.get('brand', '?')} "
            f"- {product.get('name', '?')} (SKU: {product.get('sku', '?')})"
        )

        return product

    # =========================================================================
    # SAFE EXTRACTION HELPERS (handle missing/invisible elements gracefully)
    # =========================================================================
    async def _safe_text(self, locator: Locator) -> str | None:
        """Safely get inner text from a locator, return None if element missing."""
        try:
            if await locator.count() > 0:
                return await locator.inner_text(timeout=3000)
        except Exception:
            pass
        return None

    async def _safe_attribute(self, locator: Locator, attr: str) -> str | None:
        """Safely get an attribute value from a locator, return None if missing."""
        try:
            if await locator.count() > 0:
                return await locator.get_attribute(attr, timeout=3000)
        except Exception:
            pass
        return None

    # =========================================================================
    # REVIEW EXTRACTION — scrape ALL reviews from a product page
    # =========================================================================
    async def scrape_reviews(self, page: Page, settings=None) -> list[dict]:
        """
        On the already-loaded product detail page:
        1. Scroll to reviews section.
        2. Read total review count from the header.
        3. On each review "page":
           a. Click "More reviews" to reveal hidden reviews.
           b. Scrape ALL visible review divs.
           c. Click the "go forward" pagination button.
           d. Repeat until no forward button or target reached.
        4. Return the full list of review dicts.

        Target: 80-90 % of total reviews (configurable via settings).
        """
        all_reviews: list[dict] = []
        seen_ids: set[str] = set()  # deduplicate by review-list-item id

        # Target percentages
        min_pct = 0.80
        max_pct = 0.90
        if settings:
            min_pct = getattr(settings, "review_min_target_pct", 0.80)
            max_pct = getattr(settings, "review_max_target_pct", 0.90)

        try:
            # ── Dismiss any late-appearing overlays ──────────────
            # The intl popup loads asynchronously and may have
            # appeared even after the pipeline's overlay handler ran.
            try:
                intl_present = await page.evaluate(
                    "!!document.getElementById('intl-cta') || "
                    "!!document.getElementById('intl-overlay')"
                )
                if intl_present:
                    # Force-click the button if present
                    btn = page.locator("#intl-cta")
                    if await btn.count() > 0:
                        try:
                            await btn.click(force=True, timeout=3_000)
                            await page.wait_for_timeout(1_500)
                        except Exception:
                            pass
                    # JS cleanup of both elements
                    await page.evaluate("""(() => {
                        const overlay = document.getElementById('intl-overlay');
                        if (overlay) overlay.remove();
                        const btn = document.getElementById('intl-cta');
                        if (btn) btn.remove();
                        document.querySelectorAll('[id*="intl"]').forEach(
                            el => el.remove()
                        );
                        document.body.style.overflow = '';
                        document.documentElement.style.overflow = '';
                    })()""")
                    logger.info(
                        "[%s] scrape_reviews: dismissed late intl popup.",
                        self.category,
                    )
            except Exception:
                pass

            # ── Log current page URL for debugging ───────────────
            logger.debug(
                "[%s] scrape_reviews starting on URL: %s",
                self.category, page.url,
            )

            # ── DIAGNOSTIC: check page state before scrolling ────
            try:
                diag = await page.evaluate("""(() => {
                    const intlBtn = document.getElementById('intl-cta');
                    const reviewsHeader = document.getElementById('reviewsHeader');
                    const reviewItems = document.querySelectorAll("div[id^='review-list-item-']");
                    const moreBtn = document.querySelector('button.reviews-toggle');
                    const fixedEls = [...document.querySelectorAll('*')].filter(el => {
                        const s = getComputedStyle(el);
                        return (s.position === 'fixed') && el.offsetWidth > 200 && el.offsetHeight > 200;
                    });
                    return {
                        intlBtnPresent: !!intlBtn,
                        intlBtnText: intlBtn ? intlBtn.textContent.trim().substring(0,80) : null,
                        reviewsHeaderPresent: !!reviewsHeader,
                        reviewsHeaderText: reviewsHeader ? reviewsHeader.textContent.trim().substring(0,80) : null,
                        reviewItemCount: reviewItems.length,
                        moreBtnPresent: !!moreBtn,
                        moreBtnText: moreBtn ? moreBtn.textContent.trim().substring(0,80) : null,
                        fixedOverlayCount: fixedEls.length,
                        fixedOverlayTags: fixedEls.slice(0,3).map(e => e.tagName + '.' + e.className.substring(0,50)),
                        bodyOverflow: document.body.style.overflow,
                        docOverflow: document.documentElement.style.overflow,
                        bodyScrollHeight: document.body.scrollHeight,
                    };
                })()""")
                logger.info(
                    "[%s] DIAG pre-scroll: intl-cta=%s ('%s'), "
                    "#reviewsHeader=%s ('%s'), review-items=%d, "
                    "moreBtn=%s ('%s'), fixedOverlays=%d %s, "
                    "body.overflow='%s', scrollHeight=%s",
                    self.category,
                    diag.get('intlBtnPresent'), diag.get('intlBtnText'),
                    diag.get('reviewsHeaderPresent'), diag.get('reviewsHeaderText'),
                    diag.get('reviewItemCount', 0),
                    diag.get('moreBtnPresent'), diag.get('moreBtnText'),
                    diag.get('fixedOverlayCount', 0),
                    diag.get('fixedOverlayTags', []),
                    diag.get('bodyOverflow', ''),
                    diag.get('bodyScrollHeight'),
                )
            except Exception as e:
                logger.info("[%s] DIAG pre-scroll failed: %s", self.category, e)

            # ── Scroll to reviews section ────────────────────────
            # Reviews on Macy's are lazy-loaded — need to scroll
            # near them to trigger the JS that renders them.
            reviews_anchor = page.locator(REVIEW_FIELDS["reviews_section"]).first
            try:
                await reviews_anchor.scroll_into_view_if_needed(timeout=8_000)
                await page.wait_for_timeout(2_000)
            except Exception:
                # Reviews section not in DOM yet — try scrolling to
                # the bottom of the page to trigger lazy loading
                logger.debug(
                    "[%s] Reviews section not found, scrolling page to trigger lazy load.",
                    self.category,
                )
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(3_000)

                # Try once more to find the reviews section
                try:
                    reviews_anchor = page.locator(
                        REVIEW_FIELDS["reviews_section"]
                    ).first
                    await reviews_anchor.scroll_into_view_if_needed(timeout=5_000)
                    await page.wait_for_timeout(2_000)
                except Exception:
                    logger.debug(
                        "[%s] Reviews section still not found after scroll.",
                        self.category,
                    )

            # ── DIAGNOSTIC: check page state AFTER scroll ────────
            try:
                diag2 = await page.evaluate("""(() => {
                    const intlBtn = document.getElementById('intl-cta');
                    const reviewsHeader = document.getElementById('reviewsHeader');
                    const reviewItems = document.querySelectorAll("div[id^='review-list-item-']");
                    const fixedEls = [...document.querySelectorAll('*')].filter(el => {
                        const s = getComputedStyle(el);
                        return (s.position === 'fixed') && el.offsetWidth > 200 && el.offsetHeight > 200;
                    });
                    // Check for any dialog/modal that might be visible
                    const dialogs = document.querySelectorAll('[role="dialog"], [aria-modal="true"]');
                    const visibleDialogs = [...dialogs].filter(d => {
                        const s = getComputedStyle(d);
                        return s.display !== 'none' && s.visibility !== 'hidden';
                    });
                    return {
                        intlBtnPresent: !!intlBtn,
                        reviewsHeaderPresent: !!reviewsHeader,
                        reviewsHeaderText: reviewsHeader ? reviewsHeader.textContent.trim().substring(0,80) : null,
                        reviewItemCount: reviewItems.length,
                        fixedOverlayCount: fixedEls.length,
                        visibleDialogCount: visibleDialogs.length,
                        visibleDialogHTML: visibleDialogs.length > 0
                            ? visibleDialogs[0].outerHTML.substring(0,200) : null,
                        scrollY: window.scrollY,
                    };
                })()""")
                logger.info(
                    "[%s] DIAG post-scroll: intl-cta=%s, "
                    "#reviewsHeader=%s ('%s'), review-items=%d, "
                    "fixedOverlays=%d, visibleDialogs=%d, scrollY=%s",
                    self.category,
                    diag2.get('intlBtnPresent'),
                    diag2.get('reviewsHeaderPresent'),
                    diag2.get('reviewsHeaderText'),
                    diag2.get('reviewItemCount', 0),
                    diag2.get('fixedOverlayCount', 0),
                    diag2.get('visibleDialogCount', 0),
                    diag2.get('scrollY'),
                )
                if diag2.get('visibleDialogHTML'):
                    logger.info(
                        "[%s] DIAG visible dialog HTML: %s",
                        self.category, diag2['visibleDialogHTML'],
                    )
            except Exception as e:
                logger.info("[%s] DIAG post-scroll failed: %s", self.category, e)

            # ── Read total review count ──────────────────────────
            total_reviews = 0
            # Try primary selector (#reviewsHeader)
            count_locator = page.locator(REVIEW_FIELDS["review_count"]).first
            count_text = await self._safe_text(count_locator)
            if not count_text and "review_count_fallback" in REVIEW_FIELDS:
                # Try fallback selector (span.h5.margin-right-xs)
                fb_locator = page.locator(REVIEW_FIELDS["review_count_fallback"]).first
                count_text = await self._safe_text(fb_locator)
                if count_text:
                    logger.info(
                        "[%s] Using fallback review count selector: '%s'",
                        self.category, count_text,
                    )
            if count_text:
                match = re.search(r"(\d[\d,]*)", count_text)
                if match:
                    total_reviews = int(match.group(1).replace(",", ""))

            # ── Fallback: if review count still 0, click
            #    "More reviews" to expand the section, then re-check. ─
            if total_reviews == 0:
                more_btn = page.locator(REVIEW_FIELDS["more_reviews_button"])
                more_count = await more_btn.count()
                if more_count > 0:
                    logger.info(
                        "[%s] Review count not found, but 'More reviews' "
                        "button exists — clicking to expand.",
                        self.category,
                    )
                    try:
                        await more_btn.first.scroll_into_view_if_needed(timeout=5_000)
                        await page.wait_for_timeout(500)
                        await more_btn.first.click(timeout=5_000)
                        await page.wait_for_timeout(3_000)

                        # Re-check both selectors
                        count_text = await self._safe_text(count_locator)
                        if not count_text and "review_count_fallback" in REVIEW_FIELDS:
                            fb_locator = page.locator(REVIEW_FIELDS["review_count_fallback"]).first
                            count_text = await self._safe_text(fb_locator)
                        if count_text:
                            match = re.search(r"(\d[\d,]*)", count_text)
                            if match:
                                total_reviews = int(
                                    match.group(1).replace(",", "")
                                )
                                logger.info(
                                    "[%s] After 'More reviews' click: "
                                    "found %d reviews.",
                                    self.category, total_reviews,
                                )
                        else:
                            # Dump diagnostics to find review count element
                            diag3 = await page.evaluate("""(() => {
                                const rh = document.getElementById('reviewsHeader');
                                const items = document.querySelectorAll("div[id^='review-list-item-']");
                                const fwd = document.querySelector('button.pagination-next[aria-label*="Go forward"]');
                                // Search for any element containing "reviews" text
                                const allText = [];
                                document.querySelectorAll('*').forEach(el => {
                                    const t = el.textContent.trim();
                                    if (t.match(/\\d+\\s*review/i) && t.length < 100) {
                                        allText.push({
                                            tag: el.tagName,
                                            id: el.id || '',
                                            cls: el.className.substring(0,60),
                                            text: t.substring(0,80)
                                        });
                                    }
                                });
                                // Deduplicate by keeping only leaf-ish matches
                                const unique = allText.filter((item, i) =>
                                    !allText.some((other, j) => j !== i &&
                                        other.text.length < item.text.length &&
                                        item.text.includes(other.text))
                                ).slice(0, 5);
                                return {
                                    reviewsHeaderExists: !!rh,
                                    reviewsHeaderText: rh ? rh.textContent.trim().substring(0,80) : null,
                                    reviewItemCount: items.length,
                                    forwardBtnExists: !!fwd,
                                    reviewCountTexts: unique,
                                };
                            })()""")
                            logger.info(
                                "[%s] DIAG after 'More reviews': "
                                "#reviewsHeader=%s, items=%d, fwdBtn=%s, "
                                "texts containing 'review': %s",
                                self.category,
                                diag3.get('reviewsHeaderExists'),
                                diag3.get('reviewItemCount', 0),
                                diag3.get('forwardBtnExists'),
                                diag3.get('reviewCountTexts', []),
                            )
                    except Exception as e:
                        logger.info(
                            "[%s] 'More reviews' fallback click failed: %s",
                            self.category, e,
                        )

            logger.info(
                "[%s] Total reviews reported: %d  (page URL: %s)",
                self.category, total_reviews, page.url,
            )

            if total_reviews == 0:
                # No reviews at all
                return all_reviews

            target_count = int(total_reviews * max_pct)
            min_count = int(total_reviews * min_pct)
            review_page = 0
            # Track whether we already clicked "More reviews" above
            already_expanded = total_reviews > 0 and (
                await page.locator(REVIEW_FIELDS["go_forward_button"]).count() > 0
            )

            # ── Paginate through review pages ────────────────────
            logger.info(
                "[%s] DEBUG ══ Starting pagination loop. Target: %d (%.0f%%), min: %d (%.0f%%)",
                self.category, target_count, max_pct * 100, min_count, min_pct * 100,
            )
            while True:
                review_page += 1
                logger.info(
                    "[%s] DEBUG ── PAGE %d ── BEGIN ──────────────────",
                    self.category, review_page,
                )

                # Click "More reviews" ONLY on the first page, and only
                # if we didn't already expand it in the fallback above.
                # On subsequent pages (after forward-click pagination),
                # reviews are already expanded. Clicking "More reviews"
                # again acts as a toggle that collapses the section and
                # destroys the pagination controls.
                more_btn = page.locator(REVIEW_FIELDS["more_reviews_button"])
                more_btn_count = await more_btn.count()
                logger.info(
                    "[%s] DEBUG [page %d] Step 1: 'More reviews' button count = %d",
                    self.category, review_page, more_btn_count,
                )
                if review_page == 1 and more_btn_count > 0 and not already_expanded:
                    try:
                        more_visible = await more_btn.first.is_visible()
                        logger.info(
                            "[%s] DEBUG [page %d] Step 1: 'More reviews' visible = %s, scrolling into view…",
                            self.category, review_page, more_visible,
                        )
                        await more_btn.first.scroll_into_view_if_needed(timeout=5_000)
                        await page.wait_for_timeout(500)
                        await more_btn.first.click(timeout=5_000)
                        logger.info(
                            "[%s] DEBUG [page %d] Step 1: 'More reviews' CLICKED OK",
                            self.category, review_page,
                        )
                        # Wait for expansion to fully settle
                        await page.wait_for_timeout(2_000)
                    except Exception as e:
                        logger.info(
                            "[%s] DEBUG [page %d] Step 1: 'More reviews' click FAILED: %s",
                            self.category, review_page, e,
                        )

                # Scrape ALL visible review divs on this page
                review_items = page.locator(REVIEW_FIELDS["review_item"])
                count = await review_items.count()
                logger.info(
                    "[%s] DEBUG [page %d] Step 2: review_item divs found = %d, seen_ids size = %d",
                    self.category, review_page, count, len(seen_ids),
                )
                page_new = 0

                for i in range(count):
                    item = review_items.nth(i)
                    # Deduplicate by element id
                    item_id = await item.get_attribute("id") or ""
                    if item_id and item_id in seen_ids:
                        continue
                    if item_id:
                        seen_ids.add(item_id)

                    review_data = await self._extract_single_review(item)
                    if review_data:
                        all_reviews.append(review_data)
                        page_new += 1

                logger.info(
                    "[%s] DEBUG [page %d] Step 2: SCRAPED %d new reviews (total: %d / %d)",
                    self.category, review_page, page_new,
                    len(all_reviews), total_reviews,
                )

                # Check if we've reached our target
                if len(all_reviews) >= target_count:
                    logger.info(
                        "[%s] Reached target (%d/%d = %.0f%%). Stopping.",
                        self.category, len(all_reviews), total_reviews,
                        100 * len(all_reviews) / max(total_reviews, 1),
                    )
                    break

                # Click "go forward" to load next review page
                fwd_btn = page.locator(REVIEW_FIELDS["go_forward_button"])
                fwd_count = await fwd_btn.count()
                fwd_visible = False
                fwd_enabled = False
                fwd_aria = ""
                if fwd_count > 0:
                    try:
                        fwd_visible = await fwd_btn.first.is_visible()
                        fwd_enabled = await fwd_btn.first.is_enabled()
                        fwd_aria = await fwd_btn.first.get_attribute("aria-label") or ""
                    except Exception:
                        pass
                logger.info(
                    "[%s] DEBUG [page %d] Step 3: forward button count=%d, visible=%s, "
                    "enabled=%s, aria-label='%s'",
                    self.category, review_page, fwd_count, fwd_visible,
                    fwd_enabled, fwd_aria,
                )

                if fwd_count > 0:
                    try:
                        # Try normal scroll + click first
                        logger.info(
                            "[%s] DEBUG [page %d] Step 3a: scrolling forward button into view…",
                            self.category, review_page,
                        )
                        await fwd_btn.first.scroll_into_view_if_needed(timeout=5_000)
                        await page.wait_for_timeout(500)
                        logger.info(
                            "[%s] DEBUG [page %d] Step 3b: clicking forward button (normal click)…",
                            self.category, review_page,
                        )
                        await fwd_btn.first.click(timeout=5_000)
                        logger.info(
                            "[%s] DEBUG [page %d] Step 3b: forward button CLICKED OK",
                            self.category, review_page,
                        )
                    except Exception as e:
                        # Fallback: use JavaScript click (bypasses viewport)
                        logger.info(
                            "[%s] DEBUG [page %d] Step 3b: normal click FAILED: %s — trying JS click",
                            self.category, review_page, e,
                        )
                        try:
                            await fwd_btn.first.evaluate("el => el.click()")
                            logger.info(
                                "[%s] DEBUG [page %d] Step 3c: JS click OK",
                                self.category, review_page,
                            )
                        except Exception as e2:
                            logger.info(
                                "[%s] DEBUG [page %d] Step 3c: JS click FAILED: %s — STOPPING",
                                self.category, review_page, e2,
                            )
                            break

                    # Wait for new reviews to load
                    logger.info(
                        "[%s] DEBUG [page %d] Step 4: waiting 3s for new reviews to load…",
                        self.category, review_page,
                    )
                    await page.wait_for_timeout(3_000)

                    # Check how many review items exist AFTER the click
                    new_count = await page.locator(REVIEW_FIELDS["review_item"]).count()
                    logger.info(
                        "[%s] DEBUG [page %d] Step 4: review_item count AFTER click = %d (was %d before)",
                        self.category, review_page, new_count, count,
                    )

                    # Scroll back to top of reviews
                    try:
                        reviews_top = page.locator(
                            REVIEW_FIELDS["reviews_section"]
                        ).first
                        await reviews_top.scroll_into_view_if_needed(timeout=5_000)
                        logger.info(
                            "[%s] DEBUG [page %d] Step 5: scrolled back to reviews top OK",
                            self.category, review_page,
                        )
                        await page.wait_for_timeout(2_000)
                    except Exception as e:
                        logger.info(
                            "[%s] DEBUG [page %d] Step 5: scroll back FAILED: %s",
                            self.category, review_page, e,
                        )
                else:
                    # No more forward button — last page reached
                    logger.info(
                        "[%s] No more review pages. Scraped %d / %d (%.0f%%).",
                        self.category, len(all_reviews), total_reviews,
                        100 * len(all_reviews) / max(total_reviews, 1),
                    )
                    break

            # Final summary
            pct = 100 * len(all_reviews) / max(total_reviews, 1)
            status = "OK" if len(all_reviews) >= min_count else "BELOW TARGET"
            logger.info(
                "[%s] Review scraping %s: %d / %d (%.0f%%)",
                self.category, status, len(all_reviews), total_reviews, pct,
            )

        except Exception as e:
            logger.warning("[%s] Error extracting reviews: %s", self.category, e)

        return all_reviews

    # =========================================================================
    # EXTRACT ONE REVIEW from a review container locator
    # =========================================================================
    async def _extract_single_review(
        self, review: Locator,
    ) -> dict:
        """
        Extract all fields from a single review container element.

        Args:
            review:  Playwright Locator scoped to one review div.

        Returns a dict with keys:
            review_title, review_body, review_rating, review_date,
            recommendation, badge, syndication_source, review_images
        """
        data: dict = {
            "review_title": "",
            "review_body": "",
            "review_rating": "",
            "review_date": "",
            "recommendation": "no",
            "badge": "none",
            "syndication_source": "none",
            "review_images": "none",
        }

        # ── Title ────────────────────────────────────────────
        title = await self._safe_text(review.locator(REVIEW_FIELDS["review_title"]).first)
        if title:
            data["review_title"] = title.strip()

        # ── Body ─────────────────────────────────────────────
        body = await self._safe_text(review.locator(REVIEW_FIELDS["review_body"]).first)
        if body:
            data["review_body"] = body.strip()

        # ── Star rating (count filled + half) ────────────────
        filled_count = await review.locator(REVIEW_FIELDS["star_filled"]).count()
        half_count = await review.locator(REVIEW_FIELDS["star_half"]).count()
        rating = filled_count + (0.5 * half_count)
        if rating > 0:
            data["review_rating"] = str(int(rating)) if rating == int(rating) else str(rating)

        # ── Date ─────────────────────────────────────────────
        date_text = await self._safe_text(review.locator(REVIEW_FIELDS["review_date"]).first)
        if date_text:
            data["review_date"] = date_text.strip()

        # ── Recommendation ───────────────────────────────────
        rec_locator = review.locator(REVIEW_FIELDS["recommendation"])
        if await rec_locator.count() > 0:
            rec_text = await self._safe_text(rec_locator.first)
            if rec_text and "recommend" in rec_text.lower():
                data["recommendation"] = "yes"

        # ── Badge ────────────────────────────────────────────
        badge_locator = review.locator(REVIEW_FIELDS["badge"])
        if await badge_locator.count() > 0:
            badge_text = await self._safe_text(badge_locator.first)
            if badge_text:
                data["badge"] = badge_text.strip()

        # ── Syndication source ───────────────────────────────
        synd_locator = review.locator(REVIEW_FIELDS["syndication_source"])
        if await synd_locator.count() > 0:
            synd_text = await self._safe_text(synd_locator.first)
            if synd_text:
                match = re.search(r"from\s+(.+)", synd_text, re.IGNORECASE)
                if match:
                    data["syndication_source"] = match.group(1).strip()
                else:
                    data["syndication_source"] = synd_text.strip()

        # ── Review images ────────────────────────────────────
        img_locator = review.locator(REVIEW_FIELDS["review_images"])
        if await img_locator.count() > 0:
            img_src = await self._safe_attribute(img_locator.first, "src")
            if img_src:
                data["review_images"] = img_src

        return data

    # =========================================================================
    # PRICE CLEANING
    # =========================================================================
    @staticmethod
    def _clean_price(raw_price: str) -> str:
        """
        Clean price text: remove extra whitespace, extract just the dollar amount.
        Input:  '  $50.00  $67.00 value'
        Output: '$50.00'
        """
        if not raw_price:
            return ""
        # Find the first dollar amount in the string
        match = re.search(r"\$[\d,]+\.?\d*", raw_price.strip())
        return match.group(0) if match else raw_price.strip()