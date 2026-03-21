"""playwright_scraper.py -- headless browser MAP tracker for JS-rendered pages."""

import asyncio
import csv
import os
import smtplib
from datetime import datetime
from email.mime.text import MIMEText

import httpx
from parsel import Selector
from playwright.async_api import async_playwright

TARGET_URL = "https://www.scrapingcourse.com/javascript-rendering"

# MAP thresholds: product name -> MAP floor
# Chaz Kangeroo Hoodie lists at $52 -- below the $59.99 MAP floor, triggering
# a violation on the first run. The other 2 products are at or above their floors.
MAP_PRICES = {
    "Chaz Kangeroo Hoodie": 59.99,
    "Teton Pullover Hoodie": 70.00,
    "Bruno Compete Hoodie": 63.00,
}

ALERT_EMAIL = "compliance@yourbrand.com"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "alerts@yourbrand.com"
SMTP_PASS = "your_app_password"


def demonstrate_httpx_failure():
    """
    Show that httpx returns no prices from a JS-rendered page.
    Run this before the Playwright scraper to observe the difference.
    """
    print("Fetching with httpx (no JS execution)...")
    response = httpx.get(TARGET_URL)
    tree = Selector(text=response.text)
    prices = tree.css(".product-price").getall()
    print(f"  Prices found by httpx: {len(prices)}")
    print(f"  JS fallback message present: {'Enable JavaScript' in response.text}")
    print()


class MAPTracker:

    def __init__(self):
        # Decodo residential proxy (required).
        proxy_user = os.environ.get("DECODO_PROXY_USERNAME") or os.environ.get("DECODO_USERNAME")
        proxy_pass = os.environ.get("DECODO_PROXY_PASSWORD") or os.environ.get("DECODO_PASSWORD")
        if not proxy_user or not proxy_pass:
            raise ValueError(
                "Decodo proxy required. Set DECODO_PROXY_USERNAME and DECODO_PROXY_PASSWORD "
                "(or DECODO_USERNAME and DECODO_PASSWORD)."
            )
        self.proxy_config = {
            "server": "http://gate.decodo.com:7000",
            "username": proxy_user,
            "password": proxy_pass,
        }

    async def scrape_product_grid(self, page) -> list[dict]:
        """
        Navigate to the JS-rendered product listing and extract all products.
        httpx returns an empty product grid for this URL.
        Playwright executes the JS and exposes the full product list.
        """
        # Use domcontentloaded (less strict than networkidle) - proxy can delay networkidle
        await page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=90000)
        await asyncio.sleep(3)  # Allow JS to render product grid

        # Wait for the JS-rendered product grid to appear
        await page.wait_for_selector("#product-grid .product-item", timeout=15000)

        products = await page.evaluate('''() => {
            const items = document.querySelectorAll("#product-grid .product-item");
            return Array.from(items).map(item => {
                const nameEl = item.querySelector(".product-name");
                const priceEl = item.querySelector(".product-price");
                const name = nameEl ? nameEl.textContent.trim() : "";
                const raw = priceEl ? priceEl.textContent.replace(/[^0-9.]/g, "") : "";
                const price = raw ? parseFloat(raw) : null;
                return { name, price };
            });
        }''')

        return products

    def classify_violation(self, listed_price: float, map_floor: float) -> str:
        """Grade the result: clean, warning (within 5% of MAP), or violation."""
        if listed_price >= map_floor:
            return "clean"
        elif listed_price >= map_floor * 0.95:
            return "warning"
        else:
            return "violation"

    def send_alert(self, subject: str, body: str):
        """Send email alert for confirmed violations."""
        try:
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = SMTP_USER
            msg["To"] = ALERT_EMAIL
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
                server.starttls()
                server.login(SMTP_USER, SMTP_PASS)
                server.send_message(msg)
            print(f"  Alert sent: {subject}")
        except Exception as e:
            print(f"  Alert failed: {e}")

    async def run(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                channel="chrome",
                proxy=self.proxy_config,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-http2",
                ],
            )
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
            )
            page = await context.new_page()
            await page.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', { get: () => undefined });"
            )

            print("Fetching with Playwright (JS execution enabled)...")
            scraped_products = await self.scrape_product_grid(page)
            print(f"  Products found by Playwright: {len(scraped_products)}\n")

            await context.close()
            await browser.close()

            # Cross-reference scraped prices against MAP thresholds
            results = []
            for product in scraped_products:
                if product["name"] not in MAP_PRICES or product["price"] is None:
                    continue

                map_floor = MAP_PRICES[product["name"]]
                status = self.classify_violation(product["price"], map_floor)
                gap = round(product["price"] - map_floor, 2)

                row = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "product": product["name"],
                    "retailer": "ScrapingCourse",
                    "listed_price": product["price"],
                    "map_floor": map_floor,
                    "gap": gap,
                    "status": status,
                    "url": TARGET_URL,
                }
                results.append(row)

                symbol = {"clean": "[OK]", "warning": "[!!]", "violation": "[XX]"}[status]
                print(f"Checking: {product['name']}")
                print(f"  {symbol} ${product['price']} vs MAP ${map_floor} [{status.upper()}]")

                if status == "violation":
                    self.send_alert(
                        f"MAP VIOLATION: {product['name']} @ ScrapingCourse",
                        (
                            f"{product['name']} is listed at ${product['price']}, "
                            f"${abs(gap):.2f} below MAP floor of ${map_floor}.\n\n"
                            f"URL: {TARGET_URL}"
                        ),
                    )

            self.save_results(results)
            self.print_summary(results)

    def save_results(self, results: list, filename: str = "map_violations.csv"):
        if not results:
            print("No results to save.")
            return
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
        print(f"\nSaved {len(results)} records to {filename}")

    def print_summary(self, results: list):
        violations = sum(1 for r in results if r["status"] == "violation")
        warnings = sum(1 for r in results if r["status"] == "warning")
        clean = sum(1 for r in results if r["status"] == "clean")
        print(f"\n--- Run Summary ---")
        print(f"Products checked : {len(results)}")
        print(f"Clean            : {clean}")
        print(f"Warnings (< 5%)  : {warnings}")
        print(f"Violations       : {violations}")


if __name__ == "__main__":
    demonstrate_httpx_failure()
    tracker = MAPTracker()
    asyncio.run(tracker.run())
