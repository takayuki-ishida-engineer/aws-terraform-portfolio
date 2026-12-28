"""Shared schedule logic for the developer-access instance schedule (pre-implementation).

The expected state follows docs/architecture-v2.md "DEV RDS developer-access EC2
schedule": START cron(0 8 ? * MON-FRI *), STOP cron(0 19 ? * MON-FRI *), timezone
America/Toronto, weekends stopped, no holiday calendar. The EventBridge Scheduler
expressions (ssm_operations) and these values come from the same Terraform input
(instance_schedule_controller.schedule), so the controller and the watchdog cannot
drift apart from the schedule silently.
"""

import datetime
import json
import os
from zoneinfo import ZoneInfo

WEEKDAY_TOKENS = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")


def load_config(environ=os.environ):
    """Read and validate the non-secret schedule configuration from the environment."""
    config = {
        "timezone": environ["SCHEDULE_TIMEZONE"],
        "start_hour": int(environ["SCHEDULE_START_HOUR"]),
        "stop_hour": int(environ["SCHEDULE_STOP_HOUR"]),
        "weekdays": tuple(environ["SCHEDULE_WEEKDAYS"].split(",")),
        "grace_minutes": int(environ.get("SCHEDULE_GRACE_MINUTES", "20")),
        "instance_ids": tuple(json.loads(environ["INSTANCE_IDS"])),
        "metric_namespace": environ["METRIC_NAMESPACE"],
    }
    if not 0 <= config["start_hour"] < config["stop_hour"] <= 23:
        raise ValueError("schedule hours must satisfy 0 <= start < stop <= 23")
    if not config["weekdays"] or any(day not in WEEKDAY_TOKENS for day in config["weekdays"]):
        raise ValueError("SCHEDULE_WEEKDAYS must be a comma-separated subset of MON..SUN")
    if not 0 <= config["grace_minutes"] <= 120:
        raise ValueError("SCHEDULE_GRACE_MINUTES must be 0..120")
    if not config["instance_ids"] or any(not i.startswith("i-") for i in config["instance_ids"]):
        raise ValueError("INSTANCE_IDS must be a non-empty JSON list of instance IDs")
    ZoneInfo(config["timezone"])  # fail closed when tz data is unavailable
    return config


def expected_state(config, now_utc):
    """Return "running", "stopped" or "transition" for an aware UTC datetime.

    "transition" covers the grace window after each scheduled START/STOP, during which
    the controller may still be acting; the watchdog does not report drift there.
    """
    if now_utc.tzinfo is None:
        raise ValueError("now_utc must be timezone-aware")
    local = now_utc.astimezone(ZoneInfo(config["timezone"]))
    weekday = WEEKDAY_TOKENS[local.weekday()]
    if weekday not in config["weekdays"]:
        return "stopped"
    start = local.replace(hour=config["start_hour"], minute=0, second=0, microsecond=0)
    stop = local.replace(hour=config["stop_hour"], minute=0, second=0, microsecond=0)
    grace = datetime.timedelta(minutes=config["grace_minutes"])
    if start <= local < start + grace or stop <= local < stop + grace:
        return "transition"
    return "running" if start <= local < stop else "stopped"
