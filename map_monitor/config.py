"""config.py -- single source of truth for products, retailers, and runtime settings."""

PRODUCTS = [
    {
        "name": "Box of Chocolate Candy",
        "map_price": 12.99,   # matches .product-price-full on the detail page
        "retailers": [
            {
                "name": "WebScrapingDev",
                "url": "https://web-scraping.dev/product/1",
                "price_selector": ".price > span",
            },
        ],
    },
    {
        "name": "Hiking Boots for Outdoor Adventures",
        "map_price": 89.99,
        "retailers": [
            {
                "name": "WebScrapingDev",
                "url": "https://web-scraping.dev/product/7",
                "price_selector": ".price > span",
            },
        ],
    },
    {
        "name": "Running Shoes for Men",
        "map_price": 49.99,
        "retailers": [
            {
                "name": "WebScrapingDev",
                "url": "https://web-scraping.dev/product/21",
                "price_selector": ".price > span",
            },
        ],
    },
]

REQUEST_DELAY = 1.5
MAX_CONCURRENT = 5
ALERT_EMAIL = "compliance@yourbrand.com"
SLACK_WEBHOOK_URL = "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"

if __name__ == "__main__":
    print(f"Loaded {len(PRODUCTS)} product(s):")
    for p in PRODUCTS:
        print(f"  {p['name']} | MAP: ${p['map_price']} | Retailers: {len(p['retailers'])}")
