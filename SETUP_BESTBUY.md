# Get Real Best Buy Prices

The Best Buy API is the most reliable way to fetch live prices. It's **free** and doesn't require proxies.

## Step 1: Get Your API Key

1. Go to **https://developer.bestbuy.com/**
2. Click **Sign Up** (or Log In if you have an account)
3. Create an account and verify your email
4. After logging in, go to **API Keys** or **My Account** to find your API key
5. Copy your API key (looks like a long alphanumeric string)

## Step 2: Run the Scraper

**PowerShell:**
```powershell
$env:BESTBUY_API_KEY = "YOUR_API_KEY_HERE"
python -m map_monitor.playwright_scraper
```

**Command Prompt:**
```cmd
set BESTBUY_API_KEY=YOUR_API_KEY_HERE
python -m map_monitor.playwright_scraper
```

## Step 3: Verify

You should see output like:
```
Using Best Buy API (BESTBUY_API_KEY)
Checking: Sony WH-1000XM5
  [OK] $279.99 vs MAP $279.99 [CLEAN]
Checking: Samsung 65 QLED Q80C
  ...
Saved 3 records to map_violations.csv
```

---

**Note:** If you can't find the API key in the dashboard, check the [Best Buy API documentation](https://bestbuyapis.github.io/api-documentation/) or contact Best Buy developer support.
