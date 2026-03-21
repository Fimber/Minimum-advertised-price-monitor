"""Production-grade scheduling with persistent job state."""

import asyncio

from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .main import run_monitoring_cycle

jobstores = {
    "default": SQLAlchemyJobStore(url="sqlite:///jobs.db"),
}

scheduler = AsyncIOScheduler(jobstores=jobstores)

# High-value products: check hourly
scheduler.add_job(
    run_monitoring_cycle,
    "interval",
    hours=1,
    id="high_value_check",
    replace_existing=True,
)

# Long-tail products: check daily
scheduler.add_job(
    run_monitoring_cycle,
    "interval",
    hours=24,
    id="long_tail_check",
    replace_existing=True,
)

if __name__ == "__main__":
    scheduler.start()
    print("Scheduler running. Press Ctrl+C to stop.")
    try:
        asyncio.get_event_loop().run_forever()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        print("Scheduler stopped.")
