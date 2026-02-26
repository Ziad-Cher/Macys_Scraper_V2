# ============================================================
# Logger Configuration
# ============================================================
# Sets up a consistent logging format used across the entire
# project.  Every module calls  get_logger(__name__)  to
# receive a child logger that inherits this configuration.
#
# Output goes to both the console (stdout) and a rotating
# log file so you can review runs after the fact.
# ============================================================

import logging
import os
import sys
from logging.handlers import RotatingFileHandler


# ----------------------------------------------------------
# Module-level flag to ensure setup runs only once
# ----------------------------------------------------------
_configured = False


def setup_logging(level: str = "INFO", log_file: str = "scraper.log") -> None:
    """
    Configure the root logger with console + file handlers.
    Called once from main.py at startup.
    """
    global _configured
    if _configured:
        return
    _configured = True

    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # ----------------------------------------------------------
    # Formatter – timestamps, level, module name, message
    # ----------------------------------------------------------
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ----------------------------------------------------------
    # Console handler (stdout)
    # ----------------------------------------------------------
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    root.addHandler(console)

    # ----------------------------------------------------------
    # File handler (rotating, max 5 MB × 3 backups)
    # ----------------------------------------------------------
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger.  Usage:

        from utils.logger import get_logger
        logger = get_logger(__name__)
        logger.info("Hello!")
    """
    return logging.getLogger(name)
