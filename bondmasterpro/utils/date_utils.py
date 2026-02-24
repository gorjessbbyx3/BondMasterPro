"""Date utility functions for bond calculations."""

from datetime import date, timedelta
from typing import List, Optional, Set


# US Federal holidays (simplified - does not include observed dates)
def _federal_holidays(year: int) -> Set[date]:
    """Return a set of US federal holidays for the given year."""
    holidays = set()

    # New Year's Day
    holidays.add(date(year, 1, 1))
    # Independence Day
    holidays.add(date(year, 7, 4))
    # Christmas Day
    holidays.add(date(year, 12, 25))

    # MLK Day - 3rd Monday in January
    jan1 = date(year, 1, 1)
    first_monday = jan1 + timedelta(days=(7 - jan1.weekday()) % 7)
    holidays.add(first_monday + timedelta(weeks=2))

    # Presidents Day - 3rd Monday in February
    feb1 = date(year, 2, 1)
    first_monday = feb1 + timedelta(days=(7 - feb1.weekday()) % 7)
    holidays.add(first_monday + timedelta(weeks=2))

    # Memorial Day - last Monday in May
    may31 = date(year, 5, 31)
    holidays.add(may31 - timedelta(days=(may31.weekday()) % 7))

    # Labor Day - 1st Monday in September
    sep1 = date(year, 9, 1)
    first_monday = sep1 + timedelta(days=(7 - sep1.weekday()) % 7)
    holidays.add(first_monday)

    # Thanksgiving - 4th Thursday in November
    nov1 = date(year, 11, 1)
    first_thursday = nov1 + timedelta(days=(3 - nov1.weekday()) % 7)
    holidays.add(first_thursday + timedelta(weeks=3))

    return holidays


def is_business_day(d: date, exclude_holidays: bool = True) -> bool:
    """Check if a date is a business day."""
    if d.weekday() >= 5:  # Saturday or Sunday
        return False
    if exclude_holidays and d in _federal_holidays(d.year):
        return False
    return True


def next_business_day(d: date, exclude_holidays: bool = True) -> date:
    """Get the next business day after the given date."""
    next_day = d + timedelta(days=1)
    while not is_business_day(next_day, exclude_holidays):
        next_day += timedelta(days=1)
    return next_day


def business_days_between(
    start: date, end: date, exclude_holidays: bool = True
) -> int:
    """Count business days between two dates (exclusive of both endpoints)."""
    if start >= end:
        return 0
    count = 0
    current = start + timedelta(days=1)
    while current < end:
        if is_business_day(current, exclude_holidays):
            count += 1
        current += timedelta(days=1)
    return count


def day_count_fraction(
    start: date,
    end: date,
    convention: str = "30/360",
) -> float:
    """Calculate day count fraction using the specified convention.

    Supported conventions:
        - "30/360" (Bond basis)
        - "ACT/360" (Actual/360)
        - "ACT/365" (Actual/365)
        - "ACT/ACT" (Actual/Actual)
    """
    if convention == "30/360":
        d1 = min(start.day, 30)
        d2 = min(end.day, 30) if d1 == 30 else end.day
        return (
            360 * (end.year - start.year)
            + 30 * (end.month - start.month)
            + (d2 - d1)
        ) / 360

    actual_days = (end - start).days

    if convention == "ACT/360":
        return actual_days / 360

    if convention == "ACT/365":
        return actual_days / 365

    if convention == "ACT/ACT":
        # Simplified: use actual days / days in year
        year = start.year
        days_in_year = 366 if _is_leap_year(year) else 365
        return actual_days / days_in_year

    raise ValueError(f"Unsupported day count convention: {convention}")


def _is_leap_year(year: int) -> bool:
    """Check if a year is a leap year."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def generate_coupon_dates(
    issue_date: date,
    maturity_date: date,
    frequency: int,
) -> List[date]:
    """Generate coupon payment dates for a bond."""
    if frequency not in (1, 2, 4, 12):
        raise ValueError("Frequency must be 1, 2, 4, or 12")

    months_between = 12 // frequency
    dates = []
    current = issue_date

    while True:
        month = current.month + months_between
        year = current.year
        while month > 12:
            month -= 12
            year += 1

        day = min(current.day, _days_in_month(year, month))
        current = date(year, month, day)

        if current > maturity_date:
            break
        dates.append(current)

    if not dates or dates[-1] != maturity_date:
        dates.append(maturity_date)

    return dates


def _days_in_month(year: int, month: int) -> int:
    """Return the number of days in a given month."""
    if month in (1, 3, 5, 7, 8, 10, 12):
        return 31
    if month in (4, 6, 9, 11):
        return 30
    return 29 if _is_leap_year(year) else 28
