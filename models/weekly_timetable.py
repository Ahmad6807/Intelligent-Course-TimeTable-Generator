from dataclasses import dataclass, field
from typing import List
from models.day_schedule import DaySchedule

@dataclass
class WeeklyTimetable:
    days: List[DaySchedule] = field(default_factory=list)
