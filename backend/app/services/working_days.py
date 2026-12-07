# app/services/working_days.py
"""Working days for owner reminders: Monday to Friday on the workspace's own dates.

Version 1 has no public holidays (decision 2026-12-01). A per-workspace holiday
list can be added here later without changing the callers.
"""

from datetime import date, timedelta

_WEEKEND = frozenset({5, 6})  # Saturday, Sunday


def is_working_day(d: date) -> bool:
    return d.weekday() not in _WEEKEND


def working_days_between(start: date, end: date) -> int:
    """Working days after start, up to and including end. 0 when end is not after start."""
    if end <= start:
        return 0
    full_weeks, extra = divmod((end - start).days, 7)
    count = full_weeks * 5
    for i in range(1, extra + 1):
        if is_working_day(start + timedelta(days=full_weeks * 7 + i)):
            count += 1
    return count
