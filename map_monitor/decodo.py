"""Drop-in replacement for scraper.py using Decodo's Web Scraping API."""

import asyncio
import base64
import os

import httpx

from .config import PRODUCTS
from .scraper import parse_price

DECODO_USERNAME = os.environ.get("DECODO_USERNAME", "")
DECODO_PASSWORD = os.environ.get("DECODO_PASSWORD", "")
DECODO_API_KEY = os.environ.get(
    "DECODO_API_KEY",
    "VTAwMDAzNjcyNTY6UFdfMTA2NWE2ZDVjMGU3YjU0MDcxYzVkNzU5MTlmODA3Yzhj",
)
DECODO_ENDPOINT = "https://scraper-api.decodo.com/v2/scrape"

# Basic auth token: Base64-encoded "username:password" or pre-encoded API key
_auth_token = None


def _get_auth_token() -> str | None:
    global _auth_token
    if _auth_token:
        return _auth_token
    if DECODO_USERNAME and DECODO_PASSWORD:
        _auth_token = base64.b64encode(
            f"{DECODO_USERNAME}:{DECODO_PASSWORD}".encode()
        ).decode()
        return _auth_token
    if DECODO_API_KEY:
        _auth_token = DECODO_API_KEY  # Pre-encoded Basic token
        return _auth_token
    return None


async def fetch_price_decodo(
    client: httpx.AsyncClient,
    retailer: dict,
    product_name: str,
) -> dict:
    """Fetch price using Decodo's Web Scraping API."""
    payload = {
        "target": "universal",
        "url": retailer["url"],
        "headless": "html",
        "geo_location": "us",
    }

    try:
        token = _get_auth_token()
        if not token:
            raise ValueError("Set DECODO_USERNAME/DECODO_PASSWORD or DECODO_API_KEY")

        response = await client.post(
            DECODO_ENDPOINT,
            json=payload,
            headers={
                "Authorization": f"Basic {token}",
                "Content-Type": "application/json",
            },
            timeout=30,
        )
        response.raise_for_status()
        html = response.json()["results"][0].get("content", "")
        price = parse_price(html, retailer["price_selector"])

        if price is None:
            print(f"[WARN] parse_price returned None for {retailer['name']} via Decodo API.")

        return {
            "product": product_name,
            "retailer": retailer["name"],
            "url": retailer["url"],
            "price": price,
            "error": None,
        }

    except Exception as e:
        print(f"[ERROR] Decodo API fetch failed for {retailer['name']}: {e}")
        return {
            "product": product_name,
            "retailer": retailer["name"],
            "url": retailer["url"],
            "price": None,
            "error": str(e),
        }


async def scrape_all_products_decodo() -> list[dict]:
    """Scrape all products across all retailers via Decodo API."""
    all_results = []
    async with httpx.AsyncClient() as client:
        for product in PRODUCTS:
            tasks = [
                fetch_price_decodo(client, retailer, product["name"])
                for retailer in product["retailers"]
            ]
            results = await asyncio.gather(*tasks)
            all_results.extend(results)
    return all_results


if __name__ == "__main__":
    async def main():
        if not _get_auth_token():
            print("Set DECODO_USERNAME and DECODO_PASSWORD env vars before running.")
            return
        print("Testing Decodo scraper...")
        results = await scrape_all_products_decodo()
        for r in results:
            status = f"${r['price']:.2f}" if r["price"] else f"ERROR: {r.get('error', 'None')}"
            print(f"  {r['product']} @ {r['retailer']}: {status}")

    asyncio.run(main())
