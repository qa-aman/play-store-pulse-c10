"""Report periods. A label is either a month "MM-YYYY" or a date range "DD-MM-YYYY_to_DD-MM-YYYY" (both ends included)."""
from datetime import date, datetime, timedelta

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def _d(s: str) -> datetime:
    return datetime.strptime(s, "%d-%m-%Y")


def bounds(label: str) -> tuple[datetime, datetime]:
    """Start (inclusive) and end (exclusive)."""
    if "_to_" in label:
        a, b = label.split("_to_")
        start, end = _d(a), _d(b) + timedelta(days=1)
    else:
        m, y = (int(x) for x in label.split("-"))
        start = datetime(y, m, 1)
        end = datetime(y + m // 12, m % 12 + 1, 1)
    if end <= start:
        raise ValueError(f"Empty period: {label}")
    return start, end


def is_month(label: str) -> bool:
    return "_to_" not in label


def range_label(start: datetime, end_incl: datetime) -> str:
    return f"{start:%d-%m-%Y}_to_{end_incl:%d-%m-%Y}"


def previous(label: str) -> str:
    """The period of the same kind just before: the previous month, or a range of equal length."""
    start, end = bounds(label)
    if is_month(label):
        p = start - timedelta(days=1)
        return f"{p.month:02d}-{p.year}"
    days = (end - start).days
    return range_label(start - timedelta(days=days), start - timedelta(days=1))


def name(label: str) -> str:
    start, end = bounds(label)
    if is_month(label):
        return f"{MONTHS[start.month - 1]} {start.year}"
    return f"{start:%d-%m-%Y} to {end - timedelta(days=1):%d-%m-%Y}"


def short_name(label: str, other: str) -> str:
    """How to say this period after 'vs': 'October', 'December 2025' or 'the previous 15 days'."""
    start, end = bounds(label)
    if is_month(label):
        same_year = bounds(other)[0].year == start.year
        return MONTHS[start.month - 1] + ("" if same_year else f" {start.year}")
    return f"the previous {(end - start).days} days"


def range_text(label: str) -> str:
    start, end = bounds(label)
    return f"{start:%d-%m-%Y} to {end - timedelta(days=1):%d-%m-%Y}"


def days(label: str) -> int:
    start, end = bounds(label)
    return (end - start).days


def last_month() -> str:
    t = date.today().replace(day=1) - timedelta(days=1)
    return f"{t.month:02d}-{t.year}"
