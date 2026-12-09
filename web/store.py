"""In-memory course store for the web application.

The desktop app keeps its courses in the GUI session; the web server keeps them
in process memory so the single-page front end can add, remove and schedule a
course list. Restarting the server restores the sample week.
"""

import uuid
from typing import Dict, List, Optional

from utils.constants import DAYS_OF_WEEK
from utils.time_utils import minutes_to_time, time_to_minutes

SAMPLE_COURSES: List[Dict] = [
    {"code": "CS101", "name": "Introduction to Programming", "teacher": "Dr. Ayesha Khan", "room": "Lab 1", "day": "Monday", "time": "09:00", "duration": 90},
    {"code": "CS204", "name": "Data Structures", "teacher": "Prof. Imran Ali", "room": "Room 204", "day": "Monday", "time": "11:00", "duration": 90},
    {"code": "MA201", "name": "Linear Algebra", "teacher": "Dr. Sana Malik", "room": "Room 112", "day": "Tuesday", "time": "09:00", "duration": 90},
    {"code": "CS310", "name": "Database Systems", "teacher": "Dr. Hamza Sheikh", "room": "Lab 2", "day": "Tuesday", "time": "13:30", "duration": 120},
    {"code": "EE150", "name": "Digital Logic Design", "teacher": "Prof. Nadia Raza", "room": "Room 118", "day": "Wednesday", "time": "10:00", "duration": 90},
    {"code": "CS330", "name": "Operating Systems", "teacher": "Dr. Bilal Ahmed", "room": "Room 220", "day": "Thursday", "time": "09:30", "duration": 90},
    {"code": "ENG101", "name": "Academic Writing", "teacher": "Ms. Fatima Noor", "room": "Room 105", "day": "Thursday", "time": "14:00", "duration": 60},
    {"code": "CS350", "name": "Computer Networks", "teacher": "Dr. Ayesha Khan", "room": "Lab 3", "day": "Friday", "time": "11:00", "duration": 90},
]


def normalise_course(data: Dict) -> Dict:
    """Return a stored course dict with a fresh id and a canonical start time."""
    start = time_to_minutes(data["time"])
    day = data["day"]
    if day not in DAYS_OF_WEEK:
        raise ValueError(f"Unknown day: {day}")
    return {
        "id": uuid.uuid4().hex[:12],
        "code": data["code"].strip(),
        "name": data["name"].strip(),
        "teacher": data["teacher"].strip(),
        "room": data["room"].strip(),
        "day": day,
        "time": minutes_to_time(start),
        "duration": int(data["duration"]),
    }


class CourseStore:
    def __init__(self, seed: bool = True) -> None:
        self._courses: List[Dict] = []
        self.last_result: Optional[Dict] = None
        if seed:
            self.load_samples()

    def list(self) -> List[Dict]:
        order = {day: index for index, day in enumerate(DAYS_OF_WEEK)}
        return sorted(
            (dict(course) for course in self._courses),
            key=lambda course: (order.get(course["day"], 99), time_to_minutes(course["time"]), course["code"]),
        )

    def get(self, course_id: str) -> Optional[Dict]:
        for course in self._courses:
            if course["id"] == course_id:
                return course
        return None

    def add(self, data: Dict) -> Dict:
        course = normalise_course(data)
        self._courses.append(course)
        self.last_result = None
        return dict(course)

    def remove(self, course_id: str) -> bool:
        for index, course in enumerate(self._courses):
            if course["id"] == course_id:
                del self._courses[index]
                self.last_result = None
                return True
        return False

    def clear(self) -> None:
        self._courses = []
        self.last_result = None

    def load_samples(self) -> None:
        self._courses = [normalise_course(course) for course in SAMPLE_COURSES]
        self.last_result = None
