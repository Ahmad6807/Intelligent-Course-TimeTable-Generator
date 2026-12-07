"""Helpers for converting between clock strings and minutes since midnight."""

_TIME_HELP = "Use HH:MM (for example '14:30') or HHMM (for example '1430')."


def time_to_minutes(time_str: str) -> int:
    """Convert a clock time to minutes since midnight.

    Accepts the canonical 24-hour form ("14:30"), a shorter hour ("9:05"),
    surrounding whitespace (" 14:30 ") and the compact form ("1430", "930").
    Raises ValueError with a clear message for anything else.
    """
    if not isinstance(time_str, str):
        raise ValueError(f"Invalid time {time_str!r}. {_TIME_HELP}")

    raw = time_str.strip()
    if not raw:
        raise ValueError(f"Invalid time {time_str!r}: the value is empty. {_TIME_HELP}")

    if ":" in raw:
        pieces = raw.split(":")
        if len(pieces) != 2:
            raise ValueError(f"Invalid time {time_str!r}: too many ':' separators. {_TIME_HELP}")
        hour_text, minute_text = pieces[0].strip(), pieces[1].strip()
        if not hour_text.isdigit() or not minute_text.isdigit():
            raise ValueError(f"Invalid time {time_str!r}: hours and minutes must be digits. {_TIME_HELP}")
        hour, minute = int(hour_text), int(minute_text)
    elif raw.isdigit() and len(raw) in (3, 4):
        hour, minute = int(raw[:-2]), int(raw[-2:])
    else:
        raise ValueError(f"Invalid time {time_str!r}. {_TIME_HELP}")

    if not 0 <= hour <= 23:
        raise ValueError(f"Invalid time {time_str!r}: hour {hour} is outside 0-23.")
    if not 0 <= minute <= 59:
        raise ValueError(f"Invalid time {time_str!r}: minute {minute} is outside 0-59.")

    return hour * 60 + minute


def minutes_to_time(minutes: int) -> str:
    """Convert minutes since midnight back to a HH:MM string."""
    if not isinstance(minutes, int) or isinstance(minutes, bool):
        raise ValueError(f"Invalid minute value {minutes!r}: expected a whole number of minutes.")
    if not 0 <= minutes < 24 * 60:
        raise ValueError(f"Invalid minute value {minutes!r}: expected 0-1439 minutes since midnight.")

    hours, mins = divmod(minutes, 60)
    return f"{hours:02d}:{mins:02d}"
