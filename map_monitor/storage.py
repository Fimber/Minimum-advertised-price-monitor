"""Persist violations to JSON Lines (dev) or SQLite (production)."""

import asyncio
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import aiofiles

VIOLATIONS_FILE = Path(__file__).parent.parent / "violations.jsonl"
DB_PATH = Path(__file__).parent.parent / "violations.db"


# --- JSON Lines (lightweight, dev/small-scale) ---

async def save_violation(violation: dict) -> None:
    """Append a violation record to the JSON Lines file."""
    async with aiofiles.open(VIOLATIONS_FILE, "a") as f:
        await f.write(json.dumps(violation) + "\n")


async def load_active_violations() -> dict:
    """Return unresolved violations keyed by (product, retailer)."""
    active = {}
    if not VIOLATIONS_FILE.exists():
        return active

    async with aiofiles.open(VIOLATIONS_FILE, "r") as f:
        lines = []
        async for line in f:
            lines.append(line.strip())

    for line in lines:
        v = json.loads(line)
        key = (v["product"], v["retailer"])
        if v.get("resolved_at") is None:
            active[key] = v
        else:
            active.pop(key, None)

    return active


# --- SQLite (production) ---

def init_db(db_path: Path = DB_PATH) -> None:
    """Create the violations table if it doesn't exist."""
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS violations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            product         TEXT NOT NULL,
            retailer        TEXT NOT NULL,
            url             TEXT,
            map_price       REAL NOT NULL,
            advertised_price REAL NOT NULL,
            deviation_pct   REAL NOT NULL,
            severity        TEXT NOT NULL,
            detected_at     TEXT NOT NULL,
            resolved_at     TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_violation_db(violation: dict, db_path: Path = DB_PATH) -> None:
    """Write a violation record to SQLite."""
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        INSERT INTO violations
            (product, retailer, url, map_price, advertised_price,
             deviation_pct, severity, detected_at, resolved_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            violation["product"],
            violation["retailer"],
            violation.get("url"),
            violation["map_price"],
            violation["advertised_price"],
            violation["deviation_pct"],
            violation["severity"],
            violation["detected_at"],
            violation.get("resolved_at"),
        ),
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    async def main():
        sample = {
            "product": "Widget Pro X1",
            "retailer": "RetailerA",
            "url": "https://retailer-a.com/widget",
            "map_price": 299.00,
            "advertised_price": 249.00,
            "deviation_pct": 16.72,
            "severity": "high",
            "detected_at": datetime.now(timezone.utc).isoformat(),
            "resolved_at": None,
        }

        print("Testing JSON Lines storage...")
        await save_violation(sample)
        active = await load_active_violations()
        print(f"  Active violations: {len(active)}")

        print("Testing SQLite storage...")
        init_db()
        save_violation_db(sample)
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("SELECT COUNT(*) FROM violations").fetchone()
        conn.close()
        print(f"  Rows in violations table: {row[0]}")

    asyncio.run(main())
