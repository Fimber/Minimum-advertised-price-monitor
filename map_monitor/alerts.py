"""Severity-based alert routing via email and Slack."""

import asyncio
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx

from .config import ALERT_EMAIL, SLACK_WEBHOOK_URL

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.yourmailprovider.com")
SMTP_PORT = 587
SMTP_USER = os.environ.get("SMTP_USER", "alerts@yourbrand.com")
SMTP_PASS = os.environ.get("SMTP_PASS", "YOUR_SMTP_PASSWORD")


def send_email_alert(violation: dict) -> None:
    """Send a structured email alert for a MAP violation."""
    subject = (
        f"[MAP VIOLATION] {violation['product']} "
        f"at {violation['retailer']} -- {violation['deviation_pct']}% below MAP"
    )
    body = (
        f"Product: {violation['product']}\n"
        f"Retailer: {violation['retailer']}\n"
        f"URL: {violation['url']}\n"
        f"MAP price: ${violation['map_price']}\n"
        f"Advertised price: ${violation['advertised_price']}\n"
        f"Deviation: {violation['deviation_pct']}%\n"
        f"Severity: {violation['severity'].upper()}\n"
        f"Detected at: {violation['detected_at']} UTC"
    )

    msg = MIMEMultipart()
    msg["From"] = SMTP_USER
    msg["To"] = ALERT_EMAIL
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
    except Exception as e:
        print(f"[ERROR] Email send failed: {e}")


async def send_slack_alert(violation: dict) -> None:
    """POST a formatted violation alert to a Slack incoming webhook."""
    if not SLACK_WEBHOOK_URL or "YOUR/WEBHOOK" in SLACK_WEBHOOK_URL:
        return

    color = {"low": "#FFA500", "medium": "#FF6600", "high": "#FF0000"}[violation["severity"]]
    payload = {
        "attachments": [
            {
                "color": color,
                "title": f"MAP violation: {violation['product']} at {violation['retailer']}",
                "title_link": violation["url"],
                "fields": [
                    {"title": "MAP price", "value": f"${violation['map_price']}", "short": True},
                    {"title": "Advertised price", "value": f"${violation['advertised_price']}", "short": True},
                    {"title": "Deviation", "value": f"{violation['deviation_pct']}%", "short": True},
                    {"title": "Severity", "value": violation["severity"].upper(), "short": True},
                ],
                "footer": f"Detected at {violation['detected_at']} UTC",
            }
        ]
    }

    async with httpx.AsyncClient() as client:
        await client.post(SLACK_WEBHOOK_URL, json=payload, timeout=10.0)


async def route_alert(violation: dict) -> None:
    """Route alert to the appropriate channel based on severity."""
    severity = violation["severity"]

    if severity == "low":
        print(
            f"[LOW] MAP violation: {violation['product']} at {violation['retailer']} "
            f"(${violation['advertised_price']} vs MAP ${violation['map_price']})"
        )
    elif severity == "medium":
        await send_slack_alert(violation)
    else:
        await send_slack_alert(violation)
        send_email_alert(violation)


if __name__ == "__main__":
    from datetime import datetime, timezone

    sample_violation = {
        "product": "Widget Pro X1",
        "retailer": "RetailerA",
        "url": "https://retailer-a.com/widget",
        "map_price": 299.00,
        "advertised_price": 199.00,
        "deviation_pct": 33.44,
        "severity": "high",
        "detected_at": datetime.now(timezone.utc).isoformat(),
    }

    async def main():
        print("Routing sample violation...")
        await route_alert(sample_violation)
        print("Done. Check your Slack channel and inbox.")

    asyncio.run(main())
