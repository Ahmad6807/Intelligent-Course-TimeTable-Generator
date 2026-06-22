import random
from typing import Dict, List
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic

def hill_climbing(courses: List[Course], initial_assignment: Dict[str, TimeSlot], max_iterations: int = 1000) -> Dict[str, TimeSlot]:
    """
    Hill Climbing local search optimization.
    Takes an assignment, tries to improve it until plateuing or timeout.
    """
    current_assignment = initial_assignment.copy()
    current_h = heuristic(current_assignment, courses)
    
    for _ in range(max_iterations):
        if current_h < 1000: # 0 clashes
            break
            
        neighbor = current_assignment.copy()
        if not courses:
            break
            
        # Select random course and change its time slot
        c_idx = random.randint(0, len(courses) - 1)
        course = courses[c_idx]
        
        if len(course.possible_slots) > 1:
            current_slot = neighbor[course.name]
            other_slots = [s for s in course.possible_slots if s != current_slot]
            if other_slots:
                neighbor[course.name] = random.choice(other_slots)
        
        neighbor_h = heuristic(neighbor, courses)
        
        if neighbor_h <= current_h:
            current_assignment = neighbor
            current_h = neighbor_h
            
    return current_assignment
