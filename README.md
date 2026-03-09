# MAP Monitor

Minimum Advertised Price (MAP) compliance monitoring. Scrapes retailer product pages, compares prices against MAP thresholds, and sends severity-based alerts on violations.

## Setup

```bash
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux

pip install -r requirements.txt
playwright install chromium   # For Playwright scraper (optional)
```

## Configuration

Edit `map_monitor/config.py`:

- **PRODUCTS** – Product names, MAP prices, retailer URLs, and price selectors (CSS or XPath)
- **REQUEST_DELAY** – Seconds between requests (default: 1.5)
- **MAX_CONCURRENT** – Max simultaneous connections (default: 5)
- **ALERT_EMAIL** – Email for compliance alerts
- **SLACK_WEBHOOK_URL** – Slack webhook for notifications

## Usage

**Single run** (scrape once, check, alert, store):

```bash
python -m map_monitor.main
```

**Continuous** (simple asyncio loop, every hour):

```bash
python -m map_monitor.scheduler
```

**Production** (APScheduler with persistent job state):

```bash
python -m map_monitor.apscheduler_runner
```

**Decodo API** (for JS-rendered sites):

```bash
# Set DECODO_API_KEY or DECODO_USERNAME/DECODO_PASSWORD
python -m map_monitor.decodo
```

**Playwright** (headless browser fallback):

```bash
python -m map_monitor.playwright_scraper
```

## Project Structure

```
map_monitor/
├── config.py      # Retailer URLs, MAP values, selectors
├── scraper.py     # Static price collection (httpx + parsel)
├── decodo.py      # Decodo Web Scraping API (JS rendering)
├── checker.py     # MAP comparison, severity classification
├── alerts.py      # Severity-based routing (low/medium/high)
├── storage.py     # JSONL + SQLite persistence
├── main.py        # Orchestration, deduplication
├── scheduler.py   # Simple in-process scheduler
├── apscheduler_runner.py  # Production scheduler with job store
├── utils.py       # Retry wrapper, health logging
├── scaling.py     # Batch processing for large catalogues
├── playwright_scraper.py  # Headless browser fallback
└── observation_window.py  # Multi-cycle persistence check
```

## Alert Routing

- **Low** (<5% below MAP): Print to stdout
- **Medium** (5–15% below): Slack
- **High** (>15% below): Slack + Email

## Storage

- **violations.jsonl** – JSON Lines for dev (append-only)
- **violations.db** – SQLite for production
