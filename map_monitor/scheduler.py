"""Simple in-process interval scheduler using asyncio."""

import asyncio

from .main import run_monitoring_cycle


async def run_forever(interval_seconds: int = 3600) -> None:
    """Run MAP monitoring on a fixed interval until the process is stopped."""
    while True:
        print("Starting monitoring cycle...")
        await run_monitoring_cycle()
        print(f"Cycle complete. Next run in {interval_seconds}s.")
        await asyncio.sleep(interval_seconds)


if __name__ == "__main__":
    asyncio.run(run_forever(interval_seconds=3600))
