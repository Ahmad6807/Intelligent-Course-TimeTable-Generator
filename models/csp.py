from typing import List, Dict, Tuple
from models.time_slot import TimeSlot

def is_valid_assignment(assignment: Dict[str, TimeSlot]) -> bool:
    """
    Check if the given assignment contains any time clashes.
    As per PRD, any overlap of time intervals is considered a clash.
    """
    course_names = list(assignment.keys())
    for i in range(len(course_names)):
        for j in range(i + 1, len(course_names)):
            slot1 = assignment[course_names[i]]
            slot2 = assignment[course_names[j]]
            if slot1.overlaps(slot2):
                return False
    return True

def get_clashes(assignment: Dict[str, TimeSlot]) -> List[Tuple[str, str]]:
    """
    Return a list of pairs of course names that uniquely clash in the assignment.
    """
    clashes = []
    course_names = list(assignment.keys())
    for i in range(len(course_names)):
        for j in range(i + 1, len(course_names)):
            slot1 = assignment[course_names[i]]
            slot2 = assignment[course_names[j]]
            if slot1.overlaps(slot2):
                clashes.append((course_names[i], course_names[j]))
    return clashes
