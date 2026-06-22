from dataclasses import dataclass, field
from typing import List, Dict
from models.course import Course
from models.time_slot import TimeSlot

@dataclass
class DaySchedule:
    day_name: str
    courses: List[Course] = field(default_factory=list)
    assignment: Dict[str, TimeSlot] = field(default_factory=dict) # Course name to final selected slot
