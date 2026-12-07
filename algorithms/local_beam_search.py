from typing import Dict, List, Optional, Tuple
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic

BEAM_EXPANSION_LIMIT = 50000


def _state_key(state: Dict[str, TimeSlot]) -> Tuple[Tuple[str, int, int, str], ...]:
    """Identity of a state: course, start, end and room.

    Hashing on start minutes alone collapsed states that differ by room or end
    time, which could discard the only clash-free branch.
    """
    return tuple(sorted(
        (name, slot.start, slot.end, slot.room)
        for name, slot in state.items()
    ))


def local_beam_search(courses: List[Course], k: int = 5, max_iterations: int = 100,
                      expansion_limit: int = BEAM_EXPANSION_LIMIT) -> Optional[Dict[str, TimeSlot]]:
    """
    Local Beam Search algorithm.
    Keeps track of k states and explores successors.
    Returns a clash-free assignment, or None if the cap/iterations run out.
    """
    if not courses:
        return {}

    schedulable = [c for c in courses if c.possible_slots]
    if not schedulable:
        return None

    start_state = {c.name: c.possible_slots[0] for c in schedulable}
    states = [start_state]
    visited = {_state_key(start_state)}
    expansions = 0

    for _ in range(max_iterations):
        for state in states:
            if heuristic(state, courses) < 1000: # clash-free
                return state

        successors = []
        for state in states:
            for course in schedulable:
                current_slot = state.get(course.name)
                for slot in course.possible_slots:
                    if slot == current_slot:
                        continue
                    neighbor = state.copy()
                    neighbor[course.name] = slot

                    key = _state_key(neighbor)
                    if key in visited:
                        continue
                    visited.add(key)

                    successors.append((heuristic(neighbor, courses), neighbor))
                    expansions += 1

        if not successors or expansions > expansion_limit:
            break

        successors.sort(key=lambda item: item[0])
        states = [state for _, state in successors[:k]]

    for state in sorted(states, key=lambda s: heuristic(s, courses)):
        if heuristic(state, courses) < 1000:
            return state

    return None
