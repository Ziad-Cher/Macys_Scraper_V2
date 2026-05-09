# Macy's Beauty Product Scraper

A Python + Playwright web-scraping pipeline that collects product information from Macy's beauty categories (**Fragrance**, **Skincare**, **Makeup**, **Haircare**) and exports the data as CSV files.

---

## 🆕 Version 2.0 - Batch Processing & Pause/Resume

### New Features ✨

- **Headless Mode by Default** - Runs without GUI window
- **Automatic URL Tracking** - Tracks successfully scraped vs failed URLs
- **Batch Processing** - Pause and resume scraping anytime
- **Resume Failed URLs** - Automatically re-scrape only failed URLs
- **Configurable Batches** - Customize batch size for stability

### Quick Start
```bash
# Normal scraping (auto-tracks URLs)
python main.py --products

# Resume failed URLs
python main.py --resume-failed --batch-size 20
```

📖 **Full documentation**: See [QUICK_START.md](QUICK_START.md), [BATCH_PROCESSING.md](BATCH_PROCESSING.md)

---

## Project Structure

```
Macys/
├── main.py                  # Entry point – run this
├── requirements.txt         # Python dependencies
├── README.md                # You are here
│
├── config/                  # Configuration & selectors
│   ├── __init__.py
│   ├── settings.py          # URLs, delays, concurrency, paths
│   └── selectors.py         # All CSS/XPath selectors (fill these in)
│
├── scraper/                 # Core scraping logic
│   ├── __init__.py
│   ├── browser.py           # Playwright browser lifecycle
│   ├── navigator.py         # Page navigation (popup, menus, categories)
│   ├── product_scraper.py   # Product data extraction from catalog
│   ├── pagination.py        # Next-page traversal
│   └── pipeline.py          # Async orchestrator (parallelization)
│
├── data/                    # Data export
│   ├── __init__.py
│   ├── exporter.py          # CSV writer
│   └── output/              # Generated CSV files land here
│
└── utils/                   # Shared utilities
    ├── __init__.py
    ├── logger.py             # Logging setup (console + file)
    └── rate_limiter.py       # Polite random delays
```

---

## Prerequisites

| Tool   | Version  |
|--------|----------|
| Python | 3.10+    |
| pip    | latest   |

---

## Installation

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Install Playwright browsers (Chromium)
playwright install chromium
```

---

## How to Run

```bash
# Default run (opens a visible browser window)
python main.py

# Provide a custom base URL
python main.py --url https://www.macys.com

# Run headless (no GUI – faster, good for CI)
python main.py --headless

# Scrape 4 categories simultaneously
python main.py --concurrency 4

# Adjust politeness delays (seconds)
python main.py --min-delay 2 --max-delay 5

# Verbose logging
python main.py --log-level DEBUG
```

### All CLI Options

| Flag             | Default                  | Description                              |
|------------------|--------------------------|------------------------------------------|
| `--url`          | `https://www.macys.com`  | Base URL of the Macy's website           |
| `--headless`     | `False`                  | Run browser without a visible window     |
| `--concurrency`  | `2`                      | Max categories scraped in parallel       |
| `--min-delay`    | `1.0`                    | Minimum delay between requests (sec)     |
| `--max-delay`    | `3.0`                    | Maximum delay between requests (sec)     |
| `--log-level`    | `INFO`                   | Logging verbosity (DEBUG/INFO/WARN/ERR)  |

---

## Output

CSV files are written to `data/output/`:

| File                       | Contents                  |
|----------------------------|---------------------------|
| `fragrance_products.csv`   | Fragrance product catalog |
| `skincare_products.csv`    | Skincare product catalog  |
| `makeup_products.csv`      | Makeup product catalog    |
| `haircare_products.csv`    | Haircare product catalog  |

### CSV Columns

| Column      | Description                          |
|-------------|--------------------------------------|
| `id`        | Auto-incremented row number          |
| `url`       | Link to the product detail page      |
| `sku`       | Product ID / SKU                     |
| `brand`     | Brand name                           |
| `name`      | Product name                         |
| `price`     | Listed price                         |
| `image_url` | URL of the product image             |
| `category`  | Category label (Fragrance, etc.)     |

---

## How It Works

1. **Launch browser** – A single Chromium instance is started via Playwright.
2. **Parallel contexts** – Each beauty category gets its own isolated browser context (like a separate incognito session), run concurrently via `asyncio`.
3. **Navigation sequence** per category:
   - Open Macy's home page
   - Dismiss the "Continue Shopping" pop-up
   - Hover over **Beauty** in the top nav bar
   - Click the category link (e.g. *Fragrance*)
   - Scroll down to the product catalog
4. **Pagination** – The scraper loops through every page of the catalog by clicking the "next" arrow until no more pages remain.
5. **Extraction** – On each catalog page, all product cards are parsed for image, brand, name, price, URL, and SKU.
6. **Export** – Each category's products are written to a CSV file.

---

## Filling in Selectors

Before the scraper can run, you need to provide the CSS selectors that target each element on the live Macy's website. Open `config/selectors.py` and fill in every `""` placeholder:

```python
POPUP_CONTINUE_BTN = "button.continue-shopping"   # example
NAV_BEAUTY_HOVER   = "a[data-lid='Beauty']"        # example
# … and so on
```

---

## Being Respectful

- **Rate limiting** – Random delays (1–3 s by default) are added between every action.
- **Concurrent cap** – At most 2 categories run in parallel by default.
- **robots.txt** – Always check https://www.macys.com/robots.txt before scraping.
- **Don't overwhelm** – Keep concurrency low and delays generous in production.

---

## Logs

Logs go to both the console and `scraper.log` (auto-rotated at 5 MB).
