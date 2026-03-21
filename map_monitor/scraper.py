"""scraper.py -- MAP price collection from server-rendered product pages."""

import asyncio
import re
from typing import Optional

import httpx
import parsel

from .config import PRODUCTS, REQUEST_DELAY

HEADERS = {
    "User-Agent": "MAPMonitor/1.0 (compliance-bot; contact@yourbrand.com)",
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_price(response_text: str, selector: str) -> Optional[float]:
    """Extract and normalize a price from page HTML using CSS or XPath selector."""
    tree = parsel.Selector(text=response_text)

    # Detect selector type
    if selector.startswith("//") or selector.startswith("(//"):
        raw = tree.xpath(selector).get(default="")
    else:
        raw = tree.css(selector).get(default="")

    if not raw:
        return None

    # Match comma-thousands numbers as single tokens; take last match.
    # "Was $12.99 Now $9.99" correctly returns 9.99 rather than 12.99.
    matches = re.findall(r"\d[\d,]*(?:\.\d+)?", raw.strip())
    if not matches:
        return None

    try:
        return float(matches[-1].replace(",", ""))
    except ValueError:
        return None


async def fetch_price(
    client: httpx.AsyncClient,
    retailer: dict,
    product_name: str,
    delay: float = REQUEST_DELAY,
) -> dict:
    """
    Fetch a single retailer page and extract the advertised price.

    Targets web-scraping.dev/product/{id} for the demo, which serves prices
    in static HTML at .price > span. In production: point url at your
    retailer's product page and update price_selector accordingly.
    """
    await asyncio.sleep(delay)

    try:
        response = await client.get(
            retailer["url"],
            headers=HEADERS,
            timeout=15,
            follow_redirects=True,
        )
        response.raise_for_status()
        price = parse_price(response.text, retailer["price_selector"])

        if price is None:
            print(
                f"[WARN] parse_price returned None for {retailer['name']} -- "
                "selector may be broken or page structure changed."
            )

        return {
            "product": product_name,
            "retailer": retailer["name"],
            "url": retailer["url"],
            "price": price,
            "error": None,
        }

    except Exception as e:
        print(f"[ERROR] Failed to fetch {retailer['name']}: {e}")
        return {
            "product": product_name,
            "retailer": retailer["name"],
            "url": retailer["url"],
            "price": None,
            "error": str(e),
        }


async def scrape_all_retailers(product: dict) -> list[dict]:
    """Scrape all retailer pages for a product concurrently."""
    semaphore = asyncio.Semaphore(5)

    async def bounded_fetch(client, retailer):
        async with semaphore:
            return await fetch_price(client, retailer, product["name"])

    async with httpx.AsyncClient() as client:
        tasks = [
            bounded_fetch(client, retailer)
            for retailer in product["retailers"]
        ]
        return await asyncio.gather(*tasks)


async def scrape_all_products() -> list[dict]:
    """Scrape all products across all retailers."""
    all_results = []
    for product in PRODUCTS:
        results = await scrape_all_retailers(product)
        all_results.extend(results)
    return all_results


if __name__ == "__main__":
    async def main():
        print("Testing static scraper against web-scraping.dev...\n")
        results = await scrape_all_products()
        for r in results:
            status = f"${r['price']:.2f}" if r["price"] else f"ERROR: {r.get('error', 'None')}"
            print(f"  {r['product']} @ {r['retailer']}: {status}")

    asyncio.run(main())
