"""Headless browser fallback for JS-rendered retailer pages."""

import asyncio
import re
from typing import Optional

from playwright.async_api import async_playwright

from .config import PRODUCTS
from .scraper import parse_price


async def fetch_price_playwright(
    url: str,
    selector: str,
    product_name: str,
    retailer_name: str,
) -> dict:
    """Fetch a JS-rendered price using a headless Chromium browser."""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        try:
            await page.goto(url, wait_until="networkidle")
            price_text = await page.text_content(selector)
            price = None

            if price_text:
                matches = re.findall(r"\d[\d,]*(?:\.\d+)?", price_text.strip())
                price = float(matches[-1].replace(",", "")) if matches else None

            return {
                "product": product_name,
                "retailer": retailer_name,
                "url": url,
                "price": price,
                "error": None,
            }

        except Exception as e:
            return {
                "product": product_name,
                "retailer": retailer_name,
                "url": url,
                "price": None,
                "error": str(e),
            }

        finally:
            await browser.close()


async def scrape_all_products_playwright() -> list[dict]:
    """Scrape all products across all retailers using headless browser."""
    all_results = []
    for product in PRODUCTS:
        for retailer in product["retailers"]:
            result = await fetch_price_playwright(
                url=retailer["url"],
                selector=retailer["price_selector"],
                product_name=product["name"],
                retailer_name=retailer["name"],
            )
            all_results.append(result)
    return all_results


if __name__ == "__main__":
    async def main():
        print("Testing Playwright scraper...")
        results = await scrape_all_products_playwright()
        for r in results:
            status = f"${r['price']:.2f}" if r["price"] else f"ERROR: {r.get('error')}"
            print(f"  {r['product']} @ {r['retailer']}: {status}")

    asyncio.run(main())
