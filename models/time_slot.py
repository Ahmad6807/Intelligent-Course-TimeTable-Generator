from dataclasses import dataclass

@dataclass
class TimeSlot:
    start: int   # minutes since midnight
    end: int
    room: str
    
    def overlaps(self, other: "TimeSlot") -> bool:
        """Check if this time slot time-overlaps with another.
           (start1 < end2 and start2 < end1)
        """
        return self.start < other.end and other.start < self.end

    def __str__(self):
        from utils.time_utils import minutes_to_time
        return f"{minutes_to_time(self.start)}-{minutes_to_time(self.end)} ({self.room})"
