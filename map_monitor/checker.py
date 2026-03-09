"""Compare scraped prices against MAP thresholds and classify violations."""

from datetime import datetime, timezone
from typing import Optional


def check_map_compliance(
    scraped_price: float,
    map_price: float,
    product_name: str,
    retailer_name: str,
    retailer_url: str,
) -> Optional[dict]:
    """
    Compare scraped price against MAP threshold.
    Returns a violation dict if breached, None if compliant.
    """
    if scraped_price >= map_price:
        return None

    deviation_pct = round(((map_price - scraped_price) / map_price) * 100, 2)

    if deviation_pct < 5:
        severity = "low"
    elif deviation_pct < 15:
        severity = "medium"
    else:
        severity = "high"

    return {
        "product": product_name,
        "retailer": retailer_name,
        "url": retailer_url,
        "map_price": map_price,
        "advertised_price": scraped_price,
        "deviation_pct": deviation_pct,
        "severity": severity,
        "detected_at": datetime.now(timezone.utc).isoformat(),
        "resolved_at": None,
    }


if __name__ == "__main__":
    test_cases = [
        ("Widget Pro X1", "RetailerA", "https://retailer-a.com/widget", 291.00, 299.00),
        ("Widget Pro X1", "RetailerB", "https://retailer-b.com/widget", 260.00, 299.00),
        ("Widget Pro X1", "RetailerC", "https://retailer-c.com/widget", 199.00, 299.00),
        ("Widget Pro X1", "RetailerD", "https://retailer-d.com/widget", 299.00, 299.00),
    ]

    print("Running MAP compliance checks...\n")
    for product, retailer, url, scraped, map_p in test_cases:
        result = check_map_compliance(scraped, map_p, product, retailer, url)
        if result:
            print(
                f"  VIOLATION [{result['severity'].upper()}] {retailer}: "
                f"${scraped} vs MAP ${map_p} ({result['deviation_pct']}% below)"
            )
        else:
            print(f"  COMPLIANT {retailer}: ${scraped} >= MAP ${map_p}")
