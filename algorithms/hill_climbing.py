import random
from typing import Dict, List
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic


def _completed(courses: List[Course], assignment: Dict[str, TimeSlot]) -> Dict[str, TimeSlot]:
    """Return a copy of the assignment with every placeable course filled in."""
    completed = dict(assignment)
    for course in courses:
        if course.name not in completed and course.possible_slots:
            completed[course.name] = random.choice(course.possible_slots)
    return completed


def hill_climbing(courses: List[Course], initial_assignment: Dict[str, TimeSlot],
                  max_iterations: int = 1000, stagnation_limit: int = 200) -> Dict[str, TimeSlot]:
    """
    Hill Climbing local search optimization.

    Walks to the best neighbouring assignment, accepting equal-cost moves so
    plateaus can be crossed, and keeps improving until the heuristic reaches
    zero (no clashes and every course on its preferred slot) or the search
    stagnates. Returns the best assignment seen.
    """
    schedulable = [c for c in courses if c.possible_slots]
    current = _completed(schedulable, initial_assignment)
    if not schedulable:
        return current

    current_h = heuristic(current, courses)
    best = current.copy()
    best_h = current_h
    stagnation = 0

    for _ in range(max_iterations):
        if current_h == 0: # fully optimal: no clashes, no slot penalty
            break

        best_neighbor = None
        best_neighbor_h = current_h

        for course in schedulable:
            for alternative in course.possible_slots:
                if alternative == current.get(course.name):
                    continue
                neighbor = current.copy()
                neighbor[course.name] = alternative
                neighbor_h = heuristic(neighbor, courses)

                if neighbor_h < best_neighbor_h:
                    best_neighbor = neighbor
                    best_neighbor_h = neighbor_h
                elif neighbor_h == best_neighbor_h and best_neighbor is not None:
                    # Keep equal-cost options so the move choice stays varied.
                    best_neighbor = random.choice([best_neighbor, neighbor])

        if best_neighbor is None:
            # No better or equal neighbour: the search has stalled.
            stagnation += 1
            if stagnation >= stagnation_limit:
                break
            continue

        current = best_neighbor
        current_h = best_neighbor_h

        if current_h < best_h:
            best = current.copy()
            best_h = current_h
            stagnation = 0
        else:
            stagnation += 1
            if stagnation >= stagnation_limit:
                break

    return best
