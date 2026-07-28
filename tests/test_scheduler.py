from importlib import import_module

import pytest


def scheduler_module():
    try:
        return import_module("wealthpilot.scheduler")
    except ModuleNotFoundError:
        pytest.fail("wealthpilot.scheduler is not implemented")


def test_default_schedules_use_shanghai_timezone() -> None:
    scheduler = scheduler_module()

    schedules = {item.schedule_id: item for item in scheduler.default_schedules()}

    assert schedules["daily-intelligence"].hour == 7
    assert schedules["daily-intelligence"].minute == 30
    assert schedules["weekly-review"].day_of_week == "sun"
    assert schedules["weekly-review"].hour == 20
    assert all(item.timezone == "Asia/Shanghai" for item in schedules.values())

