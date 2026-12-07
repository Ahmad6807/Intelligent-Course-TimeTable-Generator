"""CSV export for finalized timetables."""

import csv
import os
from typing import Any, Dict, List

CSV_FIELDNAMES = ["Day", "Course", "Start", "End", "Room"]


def export_timetable_to_csv(filepath: str, timetable_data: List[Dict[str, Any]]) -> int:
    """Write the finalized weekly timetable to a CSV file.

    The header row is always written, even when there is nothing to export, so
    the file is always a valid CSV. Returns the number of data rows written.

    :param filepath: Path to the output CSV file.
    :param timetable_data: List of dictionaries representing rows.
                           Expected keys: 'Day', 'Course', 'Start', 'End', 'Room'
    :raises OSError: if the target directory does not exist or the file cannot be written.
    """
    rows = list(timetable_data or [])

    directory = os.path.dirname(os.path.abspath(filepath))
    if not os.path.isdir(directory):
        raise FileNotFoundError(f"Cannot export timetable: directory '{directory}' does not exist.")

    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    return len(rows)
