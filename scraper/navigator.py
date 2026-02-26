# ============================================================
# Navigator
# ============================================================
# Handles page-level navigation for the URL-based parallel
# scraping pipeline:
#   1. Navigate directly to a category page URL
#   2. Dismiss the landing pop-up ("Continue Shopping")
#   3. Scroll to the product catalog section
#
# Every action includes polite delays via the RateLimiter.
# Uses dict-based selectors from config/selectors.py.
# ============================================================

import asyncio
from playwright.async_api import Page

from config.settings import Settings
from config.selectors import (
    POPUP,
    PRODUCT_LISTING,
)
from utils.rate_limiter import RateLimiter
from utils.logger import get_logger

logger = get_logger(__name__)


class Navigator:
    """
    Stateless helper that drives a Playwright Page through
    the navigation steps required before scraping can begin.
    Uses direct URL navigation (no menu hovering / clicking).
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.rate_limiter = RateLimiter(
            min_delay=settings.min_delay_seconds,
            max_delay=settings.max_delay_seconds,
        )

    # ----------------------------------------------------------
    # Warm up context — visit homepage to establish cookies
    # ----------------------------------------------------------
    async def warm_up_context(self, page: Page) -> None:
        """
        Visit the Macy's homepage to establish session cookies
        before any category/product page navigation.  Also
        dismisses the popup if it appears and sets cookies to
        prevent the international shipping popup on later pages.
        """
        logger.info("Warming up context — visiting homepage …")
        await page.goto(
            self.settings.base_url,
            wait_until="domcontentloaded",
            timeout=60_000,
        )
        await page.wait_for_timeout(3_000)
        await self.dismiss_popup(page)

        # Set cookies to prevent the international shipping popup
        # from appearing on product pages later in the session.
        try:
            await page.context.add_cookies([
                {
                    "name": "shippingCountry",
                    "value": "US",
                    "domain": ".macys.com",
                    "path": "/",
                },
                {
                    "name": "currency",
                    "value": "USD",
                    "domain": ".macys.com",
                    "path": "/",
                },
                {
                    "name": "internationalContext",
                    "value": "false",
                    "domain": ".macys.com",
                    "path": "/",
                },
            ])
            logger.info("Set intl shipping cookies to prevent popup.")
        except Exception as e:
            logger.debug("Could not set intl cookies: %s", e)

        logger.info("Context warmed up — session cookies established.")

    # ----------------------------------------------------------
    # Dismiss the landing pop-up
    # ----------------------------------------------------------
    async def dismiss_popup(self, page: Page) -> None:
        """
        Click the "Continue Shopping" button if the pop-up
        appears.  Uses #intl-cta (stable HTML id).
        Silently continues if no pop-up is found.

        Safety: records the page URL before clicking and
        navigates back if the click caused navigation.
        """
        logger.info("Looking for landing pop-up …")
        try:
            popup_btn = page.locator(POPUP["continue_shopping_button"])
            await popup_btn.wait_for(state="visible", timeout=5_000)

            url_before = page.url
            await popup_btn.click()
            logger.info("Pop-up dismissed.")

            # Safety: check if the click caused page navigation
            await page.wait_for_timeout(1_000)
            if page.url != url_before:
                logger.warning(
                    "Pop-up click caused navigation (%s → %s). "
                    "Going back to original page.",
                    url_before, page.url,
                )
                await page.goto(
                    url_before,
                    wait_until="load",
                    timeout=60_000,
                )
                await page.wait_for_timeout(2_000)
        except Exception:
            logger.info("No pop-up detected – continuing.")
        await self.rate_limiter.wait()

    # ----------------------------------------------------------
    # Dismiss overlays on product pages (safer variant)
    # ----------------------------------------------------------
    async def dismiss_product_page_overlays(self, page: Page) -> None:
        """
        Dismiss the international shipping popup on product pages.

        The popup consists of two elements:
        - #intl-cta      -- the "Continue shopping" button
        - #intl-overlay   -- a transparent full-page backdrop with
                             onclick="closePopup()"

        Strategy (with up to 3 retries):
        1. Click #intl-cta directly via Playwright (force-click to
           bypass the overlay intercept).  If it navigates away,
           go back and retry.
        2. JS-remove #intl-overlay + #intl-cta + unlock body scroll.
        3. Escape key as final fallback.
        """
        url_before = page.url

        for attempt in range(3):
            # Check if popup is present
            intl_count = await page.locator("#intl-cta").count()
            if intl_count == 0:
                logger.info(
                    "Product-page overlay: no #intl-cta (attempt %d).",
                    attempt + 1,
                )
                break

            logger.info(
                "Product-page overlay: #intl-cta found (attempt %d) "
                "-- clicking it.",
                attempt + 1,
            )

            # ── Click the button (force=True bypasses overlay) ───
            try:
                await page.locator("#intl-cta").click(
                    force=True, timeout=5_000,
                )
                await page.wait_for_timeout(2_000)
            except Exception:
                # Fallback: JS click
                try:
                    await page.evaluate(
                        'document.getElementById("intl-cta")?.click()'
                    )
                    await page.wait_for_timeout(2_000)
                except Exception:
                    pass

            # ── If the click navigated away, go back ─────────────
            if page.url != url_before:
                logger.warning(
                    "Product-page overlay: click navigated to %s "
                    "-- going back.",
                    page.url,
                )
                await page.goto(
                    url_before,
                    wait_until="load",
                    timeout=60_000,
                )
                await page.wait_for_timeout(3_000)
                continue  # retry

            # ── JS cleanup: remove #intl-overlay + unlock body ───
            try:
                await page.evaluate("""(() => {
                    const overlay = document.getElementById('intl-overlay');
                    if (overlay) overlay.remove();
                    const btn = document.getElementById('intl-cta');
                    if (btn) btn.remove();
                    // Remove any lingering intl elements
                    document.querySelectorAll('[id*="intl"]').forEach(
                        el => el.remove()
                    );
                    document.body.style.overflow = '';
                    document.documentElement.style.overflow = '';
                })()""")
            except Exception:
                pass

            # ── Verify dismissal ─────────────────────────────────
            await page.wait_for_timeout(500)
            still = await page.locator("#intl-cta").count()
            overlay_still = await page.evaluate(
                "!!document.getElementById('intl-overlay')"
            )
            if still == 0 and not overlay_still:
                logger.info(
                    "Product-page overlay: dismissed OK (attempt %d).",
                    attempt + 1,
                )
                break
            logger.info(
                "Product-page overlay: still present after attempt %d "
                "(btn=%d, overlay=%s) -- retrying.",
                attempt + 1, still, overlay_still,
            )

        # ── Fallback: Escape key ─────────────────────────────────
        try:
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
        except Exception:
            pass

        logger.info("Product-page overlay: dismissal complete.")

    # ----------------------------------------------------------
    # Scroll to the product catalog section
    # ----------------------------------------------------------
    async def scroll_to_catalog(self, page: Page) -> None:
        """
        Incrementally scroll down the category page to trigger
        lazy-loaded product cards.  First tries to find the main
        catalog container, then checks for product cards within it.
        """
        logger.info("Scrolling to product catalog …")
        container_selector = PRODUCT_LISTING["catalog_container"]
        card_selector = PRODUCT_LISTING["product_card"]

        # Scroll down incrementally to trigger lazy-loading
        for scroll_step in range(1, 11):
            # First try to find the catalog container itself
            for container_part in container_selector.split(", "):
                container = page.locator(container_part.strip())
                if await container.count() > 0:
                    # Container found — scroll it into view
                    await container.first.scroll_into_view_if_needed()
                    await asyncio.sleep(1)
                    # Check for product cards inside the container
                    count = await container.first.locator(card_selector).count()
                    if count > 0:
                        logger.info(
                            "Found catalog container '%s' with %d product cards.",
                            container_part.strip(), count,
                        )
                        return

            # Fallback: check if cards exist anywhere on the page
            count = await page.locator(card_selector).count()
            if count > 0:
                logger.info("Found %d product cards after %d scroll(s).", count, scroll_step - 1)
                return

            # Scroll down by one viewport height
            await page.evaluate("window.scrollBy(0, window.innerHeight)")
            await asyncio.sleep(1.5)
            logger.debug("Scroll step %d …", scroll_step)

        # Final check
        count = await page.locator(card_selector).count()
        if count > 0:
            logger.info("Found %d product cards after scrolling.", count)
        else:
            logger.warning(
                "No product cards found with selector '%s'.", card_selector,
            )

    # ----------------------------------------------------------
    # URL-based navigation (used by parallel pipeline)
    # ----------------------------------------------------------
    async def navigate_to_page_url(
        self, page: Page, url: str, dismiss_popup: bool = False
    ) -> None:
        """
        Navigate directly to a category page URL and prepare
        it for scraping.  No menu hovering or clicking needed.

        Args:
            page:           Playwright Page (tab) to use.
            url:            Full URL of the catalog page.
            dismiss_popup:  If True, try to dismiss the landing
                            pop-up (only needed for the first
                            page opened in a new context).
        """
        logger.info("Navigating to %s …", url)
        await page.goto(url, wait_until="domcontentloaded")
        await self.rate_limiter.wait()

        if dismiss_popup:
            await self.dismiss_popup(page)

        await self.scroll_to_catalog(page)
