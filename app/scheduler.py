from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.workers.matcher import run_matcher_worker
from app.workers.sender import run_sender_worker


scheduler = AsyncIOScheduler()


def start_scheduler() -> None:

    scheduler.add_job(
        run_matcher_worker,
        trigger="interval",
        seconds=5,
        id="matcher_worker",
    )

    scheduler.add_job(
        run_sender_worker,
        trigger="interval",
        seconds=10,
        id="sender_worker",
    )

    scheduler.start()

def stop_scheduler() -> None:
    
    scheduler.shutdown()