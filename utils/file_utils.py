import csv
from typing import List, Dict, Any

def export_timetable_to_csv(filepath: str, timetable_data: List[Dict[str, Any]]) -> None:
    """
    Export the finalized weekly timetable to a CSV file.
    
    :param filepath: Path to the output CSV file.
    :param timetable_data: List of dictionaries representing rows.
                           Expected keys: 'Day', 'Course', 'Start', 'End', 'Room'
    """
    if not timetable_data:
        return
        
    fieldnames = ['Day', 'Course', 'Start', 'End', 'Room']
    with open(filepath, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(timetable_data)
