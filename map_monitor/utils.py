"""Retry wrapper and run health logging."""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Coroutine, TypeVar

import aiofiles
import httpx

T = TypeVar("T")
HEALTH_LOG = Path(__file__).parent.parent / "health_log.jsonl"


async def with_retry(
    func: Callable[[], Coroutine[None, None, T]],
    max_retries: int = 3,
    base_delay: float = 2.0,
) -> T:
    """Retry an async function with exponential backoff on transient HTTP errors."""
    for attempt in range(max_retries):
        try:
            return await func()
        except (httpx.TimeoutException, httpx.HTTPStatusError) as e:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2**attempt)
            print(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
            await asyncio.sleep(delay)
    raise RuntimeError("Unreachable")


async def log_run_health(
    products_checked: int,
    violations_found: int,
    errors: list[str],
) -> None:
    """Append a health record for the current monitoring run to health_log.jsonl."""
    health = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "products_checked": products_checked,
        "violations_found": violations_found,
        "errors": errors,
    }
    async with aiofiles.open(HEALTH_LOG, "a") as f:
        await f.write(json.dumps(health) + "\n")


if __name__ == "__main__":
    async def main():
        call_count = 0

        async def flaky():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise httpx.TimeoutException("simulated timeout")
            return "success"

        result = await with_retry(flaky, max_retries=3, base_delay=0.1)
        print(f"with_retry result after {call_count} attempt(s): {result}")

        await log_run_health(products_checked=10, violations_found=2, errors=[])
        print("Health record written to health_log.jsonl")

    asyncio.run(main())
