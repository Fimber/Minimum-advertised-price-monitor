"""Retailer URLs, MAP values, and selectors - single source of truth."""

PRODUCTS = [
    {
        "name": "Ubuntu Edge",
        "map_price": 499.99,
        "retailers": [
            {
                "name": "WebScraper Test",
                "url": "https://webscraper.io/test-sites/e-commerce/allinone/product/6",
                "price_selector": "span[itemprop='price']",
            },
        ],
    },
    {
        "name": "Asus ROG Strix GL702ZC-GC154T",
        "map_price": 1769.00,
        "retailers": [
            {
                "name": "WebScraper Test",
                "url": "https://webscraper.io/test-sites/e-commerce/allinone/product/57",
                "price_selector": "span[itemprop='price']",
            },
        ],
    },
    {
        "name": "Lenovo ThinkPad L460",
        "map_price": 1096.02,
        "retailers": [
            {
                "name": "WebScraper Test",
                "url": "https://webscraper.io/test-sites/e-commerce/allinone/product/94",
                "price_selector": "span[itemprop='price']",
            },
        ],
    },
]

REQUEST_DELAY = 1.5  # Seconds between requests
MAX_CONCURRENT = 5  # Simultaneous connections
ALERT_EMAIL = "compliance@yourbrand.com"
SLACK_WEBHOOK_URL = "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"

if __name__ == "__main__":
    print(f"Loaded {len(PRODUCTS)} product(s):")
    for p in PRODUCTS:
        print(f"  {p['name']} | MAP: ${p['map_price']} | Retailers: {len(p['retailers'])}")
