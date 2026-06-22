from typing import Dict, List, Optional
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.genetic_algorithm import run_ga
from algorithms.hill_climbing import hill_climbing
from algorithms.simulated_annealing import simulated_annealing
from algorithms.uninformed_search import solve_bfs
from algorithms.informed_search import heuristic
from utils.constants import (
    GA_POPULATION_SIZE,
    GA_GENERATIONS,
    HC_MAX_ITERATIONS,
    SA_INITIAL_TEMP,
    SA_COOLING_RATE
)

def optimize_schedule(courses: List[Course]) -> Optional[Dict[str, TimeSlot]]:
    """
    Main orchestrator for finding the optimal timetable for a list of courses.
    1. Genetic Algorithm as main optimizer.
    2. Refinement with Hill Climbing.
    3. Further refinement with Simulated Annealing.
    4. Fallback to BFS if GA + refinement fails to find a clash-free schedule.
    """
    if not courses:
        return {}

    # 1. Run Genetic Algorithm
    best_assignment = run_ga(
        courses,
        pop_size=GA_POPULATION_SIZE,
        generations=GA_GENERATIONS
    )
    
    # 2. Refinement with Hill Climbing
    if best_assignment:
        best_assignment = hill_climbing(
            courses,
            best_assignment,
            max_iterations=HC_MAX_ITERATIONS
        )

    # 3. Further refinement with Simulated Annealing
    if best_assignment:
        best_assignment = simulated_annealing(
            courses,
            best_assignment,
            initial_temp=SA_INITIAL_TEMP,
            cooling_rate=SA_COOLING_RATE
        )

    # Check if the result is clash-free
    if best_assignment:
        cost = heuristic(best_assignment, courses)
        if cost < 1000: # No clashes
            return best_assignment

    # 4. Fallback to BFS Search if GA & Local Search failed to find ANY valid assignment
    fallback_assignment = solve_bfs(courses)
    if fallback_assignment:
        return fallback_assignment

    return None
