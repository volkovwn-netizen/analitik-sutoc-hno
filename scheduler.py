from collections.abc import Callable
from zoneinfo import ZoneInfo

from apscheduler.jobstores.base import JobLookupError
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

TIMEZONE = ZoneInfo("Europe/Moscow")
JOB_ID = "daily_report"

scheduler = BackgroundScheduler(timezone=TIMEZONE)


def start_schedule(run_time: str, job_func: Callable) -> dict:
    try:
        hour, minute = run_time.strip().split(":")
        hour, minute = int(hour), int(minute)
    except (ValueError, AttributeError) as exc:
        return {"ok": False, "error": f"Invalid run_time format: {exc}"}

    try:
        # Remove existing job if present
        try:
            scheduler.remove_job(JOB_ID)
        except JobLookupError:
            pass
        trigger = CronTrigger(hour=hour, minute=minute, timezone=TIMEZONE)
        job = scheduler.add_job(job_func, trigger, id=JOB_ID)

        if not scheduler.running:
            scheduler.start()

        next_run = job.next_run_time.isoformat() if job.next_run_time else None
        return {"ok": True, "next_run": next_run}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def stop_schedule() -> dict:
    try:
        try:
            scheduler.remove_job(JOB_ID)
        except JobLookupError:
            pass
        return {"ok": True}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def get_status() -> dict:
    try:
        job = scheduler.get_job(JOB_ID)
        if job and job.next_run_time:
            next_run = job.next_run_time.astimezone(TIMEZONE).strftime("%d.%m.%Y %H:%M")
        else:
            next_run = None
        return {
            "running": scheduler.running,
            "next_run": next_run,
            "job_id": job.id if job else None,
        }
    except Exception:
        return {"running": False, "next_run": None, "job_id": None}


def shutdown():
    try:
        if scheduler.running:
            scheduler.shutdown(wait=False)
    except Exception:
        pass
