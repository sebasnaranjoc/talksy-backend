"""Utilidades de tiempo. Todo se guarda en UTC; el "día" depende del usuario."""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def user_zone(tz_name: str) -> ZoneInfo:
    """Resuelve la zona horaria del usuario, cayendo a UTC si el nombre no es válido."""
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def day_bounds(moment: datetime, tz_name: str) -> tuple[datetime, datetime]:
    """Inicio y fin (en UTC) del día natural del usuario que contiene `moment`."""
    zone = user_zone(tz_name)
    local_day = moment.astimezone(zone).date()
    return day_bounds_for_date(local_day, tz_name)


def day_bounds_for_date(day: date, tz_name: str) -> tuple[datetime, datetime]:
    zone = user_zone(tz_name)
    start_local = datetime.combine(day, time.min, tzinfo=zone)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def local_date(moment: datetime, tz_name: str) -> date:
    return moment.astimezone(user_zone(tz_name)).date()
