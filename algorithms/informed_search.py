from typing import Dict, List, Optional, Tuple
from queue import PriorityQueue
from models.course import Course
from models.time_slot import TimeSlot
from models.csp import is_valid_assignment, get_clashes

# Safety caps so a pathological day cannot hang the GUI.
BEST_FIRST_EXPANSION_LIMIT = 20000
A_STAR_EXPANSION_LIMIT = 20000


def heuristic(assignment: Dict[str, TimeSlot], courses: List[Course]) -> int:
    """
    Heuristic Evaluation Function.
    Returns estimated cost to reach goal. Lower cost is better.
    Calculates number of clashes strongly weighted.
    """
    clashes_count = len(get_clashes(assignment))

    penalty = 0
    for course in courses:
        slot = assignment.get(course.name)
        if slot is None:
            continue
        if course.possible_slots and slot != course.possible_slots[0]:
            penalty += 10 # Encourage picking the earliest/primary choice

    return clashes_count * 1000 + penalty


def _state_key(assignment: Dict[str, TimeSlot]) -> Tuple[Tuple[str, int, int, str], ...]:
    """Complete identity of an assignment: course name, start, end and room."""
    return tuple(sorted(
        (name, slot.start, slot.end, slot.room)
        for name, slot in assignment.items()
    ))


def _schedulable(courses: List[Course]) -> List[Course]:
    """Courses that can actually be placed (a slotless course has no domain)."""
    return [course for course in courses if course.possible_slots]


def solve_greedy_best_first(courses: List[Course],
                            expansion_limit: int = BEST_FIRST_EXPANSION_LIMIT) -> Optional[Dict[str, TimeSlot]]:
    """
    Greedy Best-First Search over partial assignments.

    Earlier versions only tried single-course moves from the primary
    assignment and gave up as soon as no single move improved the heuristic,
    which returns None for a simple clash that needs two changes. This is a
    real best-first search: every unassigned course branches over its
    possible slots, states are ordered by the heuristic, and a visited set plus
    an expansion cap bound the work.
    """
    if not courses:
        return {}

    schedule = _schedulable(courses)
    total = len(schedule)
    if total == 0:
        return None

    counter = 0
    start: Dict[str, TimeSlot] = {}
    visited = {_state_key(start)}

    queue: "PriorityQueue" = PriorityQueue()
    queue.put((heuristic(start, courses), counter, start))

    expansions = 0
    while not queue.empty() and expansions < expansion_limit:
        _, _, assignment = queue.get()
        expansions += 1

        if len(assignment) == total:
            if is_valid_assignment(assignment):
                return assignment
            continue

        next_course = schedule[len(assignment)]
        for slot in next_course.possible_slots:
            candidate = dict(assignment)
            candidate[next_course.name] = slot

            if not is_valid_assignment(candidate):
                continue

            key = _state_key(candidate)
            if key in visited:
                continue
            visited.add(key)

            counter += 1
            queue.put((heuristic(candidate, courses), counter, candidate))

    return None


def solve_a_star(courses: List[Course],
                 expansion_limit: int = A_STAR_EXPANSION_LIMIT) -> Optional[Dict[str, TimeSlot]]:
    """
    A* Search using path cost and heuristic function.
    """
    if not courses:
        return {}

    schedule = _schedulable(courses)
    total = len(schedule)
    if total == 0:
        return None

    pq: "PriorityQueue" = PriorityQueue()
    counter = 0
    visited = set()
    pq.put((0, counter, {}))

    expansions = 0
    while not pq.empty() and expansions < expansion_limit:
        _, _, assignment = pq.get()
        expansions += 1

        if len(assignment) == total:
            if is_valid_assignment(assignment):
                return assignment
            continue

        next_course = schedule[len(assignment)]
        for slot in next_course.possible_slots:
            new_assign = dict(assignment)
            new_assign[next_course.name] = slot

            if not is_valid_assignment(new_assign):
                continue

            key = _state_key(new_assign)
            if key in visited:
                continue
            visited.add(key)

            g = len(new_assign)
            h = heuristic(new_assign, courses)

            counter += 1
            pq.put((g + h, counter, new_assign))

    return None
