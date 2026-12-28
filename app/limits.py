"""Limits that keep the open app affordable (docs/SPEC.md, section 8)."""

import os
from datetime import datetime, timedelta, timezone

INDIA = timezone(timedelta(hours=5, minutes=30))

DAILY_LIMIT = 10  # trials a day, for all users together
DAILY_LIMIT_NAME = "TRIBUNAL_DAILY_LIMIT"

REASON_LIMIT = 2_000  # characters in the user's reason
FORM_LIMIT = 250_000  # bytes in 1 submitted form, far above what the field limits allow


def read_daily_limit() -> int:
    """Return the configured limit. A wrong setting stops the app instead of lifting the limit."""
    setting = os.environ.get(DAILY_LIMIT_NAME, "").strip()
    if not setting:
        return DAILY_LIMIT
    if not (setting.isascii() and setting.isdigit()):
        raise ValueError(f"{DAILY_LIMIT_NAME} must be a whole number, 0 or more")
    return int(setting)


def day_start(now: datetime) -> datetime:
    """Return the most recent midnight in India."""
    return now.astimezone(INDIA).replace(hour=0, minute=0, second=0, microsecond=0)


def next_day(now: datetime) -> datetime:
    return day_start(now) + timedelta(days=1)


def length(text: str) -> int:
    """Count characters. Browsers send each line break as 2 characters, counted here as 1."""
    return len(text.strip().replace("\r\n", "\n"))


def too_long(label: str, size: int, limit: int) -> str:
    return f"{label} must be {limit:,} characters or fewer. It has {size:,}."
