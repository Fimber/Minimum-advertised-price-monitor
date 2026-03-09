"""Semaphore-capped concurrency and batch processing for large catalogues."""

import asyncio

from .config import PRODUCTS
from .scraper import scrape_all_retailers


async def scrape_catalogue(
    products: list[dict],
    max_concurrent: int = 10,
) -> list:
    """Scrape all products with a semaphore cap on simultaneous connections."""
    semaphore = asyncio.Semaphore(max_concurrent)

    async def bounded_scrape(product):
        async with semaphore:
            return await scrape_all_retailers(product)

    tasks = [bounded_scrape(p) for p in products]
    results = await asyncio.gather(*tasks)
    return [item for sublist in results for item in sublist]


async def scrape_in_batches(
    products: list[dict],
    batch_size: int = 25,
) -> list:
    """Process large catalogues in sequential batches to control memory usage."""
    all_results = []
    for i in range(0, len(products), batch_size):
        batch = products[i : i + batch_size]
        batch_results = await scrape_catalogue(batch)
        all_results.extend(batch_results)
        print(f"Completed batch {i // batch_size + 1}: {len(all_results)} products processed.")
    return all_results


if __name__ == "__main__":
    async def main():
        print(f"Scraping {len(PRODUCTS)} product(s) in batches...")
        results = await scrape_in_batches(PRODUCTS, batch_size=25)
        print(f"Total results collected: {len(results)}")
        for r in results:
            status = f"${r['price']:.2f}" if r["price"] else f"ERROR: {r.get('error')}"
            print(f"  {r['product']} @ {r['retailer']}: {status}")

    asyncio.run(main())
