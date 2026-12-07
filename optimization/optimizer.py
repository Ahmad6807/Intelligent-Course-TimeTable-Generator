from typing import Dict, List, Optional
from models.course import Course
from models.time_slot import TimeSlot
from models.csp import is_valid_assignment
from algorithms.genetic_algorithm import run_ga
from algorithms.hill_climbing import hill_climbing
from algorithms.simulated_annealing import simulated_annealing
from algorithms.informed_search import heuristic, solve_greedy_best_first
from algorithms.uninformed_search import solve_bfs, solve_dfs
from utils.constants import (
    GA_POPULATION_SIZE,
    GA_GENERATIONS,
    HC_MAX_ITERATIONS,
    SA_INITIAL_TEMP,
    SA_COOLING_RATE
)

CLASH_COST = 1000 # heuristic() returns at least this much for any clash


def optimize_schedule(courses: List[Course]) -> Optional[Dict[str, TimeSlot]]:
    """
    Main orchestrator for finding the optimal timetable for a list of courses.
    1. Genetic Algorithm as main optimizer.
    2. Refinement with Hill Climbing.
    3. Further refinement with Simulated Annealing.
    4. Fallback searches (greedy best-first, BFS, DFS) if the refined result
       still clashes.

    Returns the cheapest clash-free assignment found (a heuristic of 0 means no
    clashes and every course on its preferred slot), or None when no clash-free
    schedule exists.
    """
    courses = list(courses)
    if not courses:
        return {}

    if not any(course.possible_slots for course in courses):
        return None

    best: Optional[Dict[str, TimeSlot]] = None
    best_cost: Optional[int] = None

    def consider(candidate: Optional[Dict[str, TimeSlot]]) -> bool:
        """Track the cheapest clash-free candidate; report whether it is optimal."""
        nonlocal best, best_cost
        if not candidate or not is_valid_assignment(candidate):
            return False
        cost = heuristic(candidate, courses)
        if best_cost is None or cost < best_cost:
            best = candidate
            best_cost = cost
        return cost == 0

    # 1. Run Genetic Algorithm
    ga_result = run_ga(
        courses,
        pop_size=GA_POPULATION_SIZE,
        generations=GA_GENERATIONS
    )
    if consider(ga_result):
        return best

    if ga_result:
        # 2. Refinement with Hill Climbing
        hill_result = hill_climbing(
            courses,
            ga_result,
            max_iterations=HC_MAX_ITERATIONS
        )
        if consider(hill_result):
            return best

        # 3. Further refinement with Simulated Annealing
        annealed_result = simulated_annealing(
            courses,
            hill_result,
            initial_temp=SA_INITIAL_TEMP,
            cooling_rate=SA_COOLING_RATE
        )
        if consider(annealed_result):
            return best

    # 4. Fallbacks in increasing cost, each bounded so the GUI cannot hang
    for solver in (solve_greedy_best_first, solve_bfs, solve_dfs):
        if consider(solver(courses)):
            return best

    return best
