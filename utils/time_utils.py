from datetime import datetime

def time_to_minutes(time_str: str) -> int:
    """Convert HH:MM 24-hour string to minutes since midnight."""
    try:
        dt = datetime.strptime(time_str, "%H:%M")
        return dt.hour * 60 + dt.minute
    except ValueError:
        raise ValueError(f"Invalid time format '{time_str}'. Expected HH:MM.")

def minutes_to_time(minutes: int) -> str:
    """Convert minutes since midnight back to an HH:MM string."""
    hours = (minutes // 60) % 24
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"
