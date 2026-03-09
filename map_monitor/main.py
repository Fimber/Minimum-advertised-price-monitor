"""Orchestrates scraping, violation detection, storage, and alerting."""

import asyncio
from datetime import datetime, timezone

from .alerts import route_alert
from .checker import check_map_compliance
from .config import PRODUCTS
from .scraper import scrape_all_products
from .storage import load_active_violations, save_violation


async def process_violations(
    new_violations: list[dict],
    active_violations: dict,
) -> None:
    """Alert on new violations, mark resolved ones in storage."""
    new_keys = {(v["product"], v["retailer"]) for v in new_violations}

    for v in new_violations:
        key = (v["product"], v["retailer"])
        if key not in active_violations:
            await save_violation(v)
            await route_alert(v)

    for key, active_v in active_violations.items():
        if key not in new_keys:
            active_v["resolved_at"] = datetime.now(timezone.utc).isoformat()
            await save_violation(active_v)
            print(f"[RESOLVED] {key[0]} at {key[1]} is back in compliance.")


async def run_monitoring_cycle() -> None:
    """Run one full scrape-compare-alert cycle across all products."""
    print(f"[{datetime.now(timezone.utc).isoformat()}] Starting monitoring cycle...")

    results = await scrape_all_products()
    active_violations = await load_active_violations()

    new_violations = []
    for r in results:
        if r["price"] is None:
            continue
        product = next((p for p in PRODUCTS if p["name"] == r["product"]), None)
        if not product:
            continue
        violation = check_map_compliance(
            r["price"], product["map_price"], r["product"], r["retailer"], r["url"]
        )
        if violation:
            new_violations.append(violation)

    await process_violations(new_violations, active_violations)
    print(f"Cycle complete. {len(new_violations)} violation(s) detected.")


if __name__ == "__main__":
    asyncio.run(run_monitoring_cycle())
