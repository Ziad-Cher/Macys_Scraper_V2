# ============================================================
# Browser Manager
# ============================================================
# Responsible for:
#   • Launching a single Playwright browser instance
#   • Creating isolated browser contexts (one per category)
#   • Applying stealth techniques to avoid bot detection
#   • Providing helper methods to open / close pages
#   • Cleaning up resources on shutdown
#
# STEALTH STRATEGY:
#   Macy's uses bot-detection that checks for automation
#   signals. We counter this by:
#     1. Launching real Chrome (channel="chrome") not Chromium
#     2. Removing the navigator.webdriver flag
#     3. Injecting stealth JS to mask automation fingerprints
#     4. Using realistic viewport, user-agent, and locale
# ============================================================

import asyncio
from typing import Optional

from playwright.async_api import (
    async_playwright,
    Browser,
    BrowserContext,
    Page,
    Playwright,
)

from config.settings import Settings
from utils.logger import get_logger

logger = get_logger(__name__)

# ----------------------------------------------------------
# Stealth JavaScript injected into every page to hide
# automation signals that bot detectors look for.
# ----------------------------------------------------------
STEALTH_JS = """
// 1. Remove the webdriver flag (most common detection)
Object.defineProperty(navigator, 'webdriver', {
    get: () => undefined,
});

// 2. Override the plugins array (real browsers have plugins)
Object.defineProperty(navigator, 'plugins', {
    get: () => [
        { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
        { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
        { name: 'Native Client', filename: 'internal-nacl-plugin' },
    ],
});

// 3. Override the languages property
Object.defineProperty(navigator, 'languages', {
    get: () => ['en-US', 'en'],
});

// 4. Mask the Chrome automation flags
if (window.chrome) {
    window.chrome.runtime = { id: undefined };
}

// 5. Override permissions query to behave like a real browser
const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) =>
    parameters.name === 'notifications'
        ? Promise.resolve({ state: Notification.permission })
        : originalQuery(parameters);
"""


class BrowserManager:
    """
    Manages the Playwright browser lifecycle with stealth
    patches to avoid bot detection on Macy's.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    # ----------------------------------------------------------
    # Async context-manager protocol
    # ----------------------------------------------------------
    async def __aenter__(self):
        """Launch Playwright with real Chrome and stealth args."""
        logger.info("Launching Playwright browser (stealth mode) …")
        self._playwright = await async_playwright().start()

        # Use real Chrome instead of Chromium — harder to fingerprint
        # Also pass args to disable automation-detection flags
        self._browser = await self._playwright.chromium.launch(
            channel="chrome",                # use installed Chrome
            headless=self.settings.headless,
            slow_mo=self.settings.slow_mo,
            args=[
                "--disable-blink-features=AutomationControlled",  # hide automation flag
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-infobars",
            ],
        )
        logger.info("Chrome launched (headless=%s)", self.settings.headless)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Gracefully shut down browser and Playwright."""
        if self._browser:
            await self._browser.close()
            logger.info("Browser closed.")
        if self._playwright:
            await self._playwright.stop()
            logger.info("Playwright stopped.")

    # ----------------------------------------------------------
    # Context & page helpers
    # ----------------------------------------------------------
    async def new_context(self) -> BrowserContext:
        """
        Create a new isolated browser context with stealth
        settings: realistic viewport, user-agent, locale,
        and timezone.
        """
        context = await self._browser.new_context(
            viewport={
                "width": self.settings.viewport_width,
                "height": self.settings.viewport_height,
            },
            user_agent=self.settings.user_agent,
            locale="en-US",
            timezone_id="America/New_York",
            # Make it look like a real desktop session
            has_touch=False,
            is_mobile=False,
            java_script_enabled=True,
        )

        # Set default timeouts for every page opened in this context
        context.set_default_timeout(self.settings.action_timeout_ms)
        context.set_default_navigation_timeout(self.settings.page_load_timeout_ms)

        # Inject stealth JS into every new page/frame before any scripts run
        await context.add_init_script(STEALTH_JS)
        logger.debug("New stealth browser context created.")
        return context

    async def new_page(self, context: BrowserContext) -> Page:
        """Open a new tab inside the given context."""
        page = await context.new_page()
        logger.debug("New page opened (stealth JS pre-injected).")
        return page
