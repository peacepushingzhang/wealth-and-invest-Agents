from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger


@dataclass(frozen=True)
class ScheduleDefinition:
    schedule_id: str
    workflow: str
    hour: int
    minute: int
    timezone: str
    day_of_week: str | None = None


def default_schedules() -> tuple[ScheduleDefinition, ...]:
    return (
        ScheduleDefinition(
            schedule_id="daily-intelligence",
            workflow="daily_intelligence",
            hour=7,
            minute=30,
            timezone="Asia/Shanghai",
        ),
        ScheduleDefinition(
            schedule_id="weekly-review",
            workflow="weekly_review",
            day_of_week="sun",
            hour=20,
            minute=0,
            timezone="Asia/Shanghai",
        ),
    )


def build_scheduler(callback: Callable[[str], None]) -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    for definition in default_schedules():
        scheduler.add_job(
            callback,
            trigger=CronTrigger(
                day_of_week=definition.day_of_week,
                hour=definition.hour,
                minute=definition.minute,
                timezone=definition.timezone,
            ),
            args=[definition.workflow],
            id=definition.schedule_id,
            replace_existing=True,
        )
    return scheduler

