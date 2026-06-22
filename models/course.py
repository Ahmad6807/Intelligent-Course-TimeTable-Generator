from dataclasses import dataclass, field
from typing import List
from models.time_slot import TimeSlot

@dataclass
class Course:
    name: str
    possible_slots: List[TimeSlot] = field(default_factory=list)
