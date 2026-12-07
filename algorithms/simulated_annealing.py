import math
import random
from typing import Dict, List
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic


def simulated_annealing(courses: List[Course], initial_assignment: Dict[str, TimeSlot],
                        initial_temp: float = 100.0, cooling_rate: float = 0.95,
                        stagnation_limit: int = 500) -> Dict[str, TimeSlot]:
    """
    Simulated Annealing algorithm.

    Probabilistically accepts worse states to escape local minima and keeps
    searching past the first clash-free schedule so the slot penalty is also
    optimised. Returns the best assignment seen: the search stops once the
    heuristic reaches zero or when it stops improving (stagnation guard).
    """
    schedulable = [c for c in courses if c.possible_slots]

    current_assignment = dict(initial_assignment)
    for course in schedulable:
        if course.name not in current_assignment:
            current_assignment[course.name] = random.choice(course.possible_slots)

    if not schedulable:
        return current_assignment

    current_h = heuristic(current_assignment, courses)

    best_assignment = current_assignment.copy()
    best_h = current_h

    temp = initial_temp
    stagnation = 0

    while temp > 0.1 and stagnation < stagnation_limit:
        if current_h == 0: # fully optimal: no clashes, no slot penalty
            return current_assignment

        neighbor = current_assignment.copy()
        course = random.choice(schedulable)

        if len(course.possible_slots) > 1:
            current_slot = neighbor.get(course.name)
            opts = [s for s in course.possible_slots if s != current_slot]
            if opts:
                neighbor[course.name] = random.choice(opts)

        neighbor_h = heuristic(neighbor, courses)
        delta = neighbor_h - current_h

        if delta < 0 or random.random() < math.exp(-delta / temp):
            current_assignment = neighbor
            current_h = neighbor_h

        if current_h < best_h:
            best_assignment = current_assignment.copy()
            best_h = current_h
            stagnation = 0
        else:
            stagnation += 1

        temp *= cooling_rate

    return best_assignment
