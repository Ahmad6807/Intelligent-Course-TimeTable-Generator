from collections import deque
from typing import Dict, List, Optional, Tuple
from models.course import Course
from models.time_slot import TimeSlot
from models.csp import is_valid_assignment

# Safety caps so an impossible day cannot hang the GUI.
BFS_STATE_LIMIT = 50000
DFS_STATE_LIMIT = 50000


def _state_key(assignment: Dict[str, TimeSlot]) -> Tuple[Tuple[str, int, int, str], ...]:
    return tuple(sorted(
        (name, slot.start, slot.end, slot.room)
        for name, slot in assignment.items()
    ))


def _schedulable(courses: List[Course]) -> List[Course]:
    return [course for course in courses if course.possible_slots]


def solve_bfs(courses: List[Course], state_limit: int = BFS_STATE_LIMIT) -> Optional[Dict[str, TimeSlot]]:
    """
    Breadth-First Search to find a clash-free assignment.
    Uses a deque, a visited set and a state cap so it always terminates.
    """
    if not courses:
        return {}

    schedule = _schedulable(courses)
    total = len(schedule)
    if total == 0:
        return None

    start: Dict[str, TimeSlot] = {}
    queue = deque([start])
    visited = {_state_key(start)}
    explored = 0

    while queue and explored < state_limit:
        assignment = queue.popleft()
        explored += 1

        if len(assignment) == total:
            if is_valid_assignment(assignment):
                return assignment
            continue

        next_course = schedule[len(assignment)]
        for slot in next_course.possible_slots:
            new_assign = dict(assignment)
            new_assign[next_course.name] = slot

            # Prune invalid paths early
            if not is_valid_assignment(new_assign):
                continue

            key = _state_key(new_assign)
            if key in visited:
                continue
            visited.add(key)
            queue.append(new_assign)

    return None


def solve_dfs(courses: List[Course], state_limit: int = DFS_STATE_LIMIT) -> Optional[Dict[str, TimeSlot]]:
    """
    Depth-First Search (Backtracking) to find a clash-free assignment.
    """
    if not courses:
        return {}

    schedule = _schedulable(courses)
    total = len(schedule)
    if total == 0:
        return None

    explored = 0

    def backtrack(assignment: Dict[str, TimeSlot]) -> Optional[Dict[str, TimeSlot]]:
        nonlocal explored

        explored += 1
        if explored > state_limit:
            return None

        if len(assignment) == total:
            return assignment

        next_course = schedule[len(assignment)]
        for slot in next_course.possible_slots:
            assignment[next_course.name] = slot
            if is_valid_assignment(assignment):
                result = backtrack(assignment)
                if result:
                    return result
            del assignment[next_course.name]
        return None

    return backtrack({})
