import math
import random
from typing import Dict, List
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic

def simulated_annealing(courses: List[Course], initial_assignment: Dict[str, TimeSlot], initial_temp: float = 100.0, cooling_rate: float = 0.95) -> Dict[str, TimeSlot]:
    """
    Simulated Annealing algorithm.
    Probablistically accepts worse states to escape local minima.
    """
    current_assignment = initial_assignment.copy()
    current_h = heuristic(current_assignment, courses)
    
    best_assignment = current_assignment.copy()
    best_h = current_h
    
    temp = initial_temp
    
    while temp > 0.1:
        if current_h < 1000: # Found a valid clash-free state
            return current_assignment
            
        neighbor = current_assignment.copy()
        if not courses:
            break
            
        c_idx = random.randint(0, len(courses) - 1)
        course = courses[c_idx]
        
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
                best_h = current_h
                best_assignment = current_assignment.copy()
                
        temp *= cooling_rate
        
    return best_assignment
