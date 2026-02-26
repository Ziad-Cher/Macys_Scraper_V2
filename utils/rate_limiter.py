# ============================================================
# Rate Limiter
# ============================================================
# Provides polite, randomised delays between requests so we
# don't overwhelm Macy's servers.
#
# Usage:
#   limiter = RateLimiter(min_delay=1.0, max_delay=3.0)
#   await limiter.wait()          # sleeps a random duration
#   await limiter.wait(fixed=2)   # sleeps exactly 2 seconds
# ============================================================

import asyncio
import random

from utils.logger import get_logger

logger = get_logger(__name__)


class RateLimiter:
    """
    Async-friendly rate limiter that injects random pauses
    between actions to respect the target website.
    """

    def __init__(self, min_delay: float = 1.0, max_delay: float = 3.0):
        """
        Args:
            min_delay: Shortest possible wait (seconds).
            max_delay: Longest possible wait (seconds).
        """
        self.min_delay = min_delay
        self.max_delay = max_delay

    # ----------------------------------------------------------
    # Primary method – await this between requests
    # ----------------------------------------------------------
    async def wait(self, fixed: float | None = None) -> None:
        """
        Sleep for a random duration between min_delay and
        max_delay, or for a fixed number of seconds if
        ``fixed`` is provided.
        """
        if fixed is not None:
            delay = fixed
        else:
            delay = random.uniform(self.min_delay, self.max_delay)

        logger.debug("Rate-limit pause: %.2f s", delay)
        await asyncio.sleep(delay)
