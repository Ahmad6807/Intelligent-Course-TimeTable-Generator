from typing import Dict, List, Optional
from queue import PriorityQueue
from models.course import Course
from models.time_slot import TimeSlot
from models.csp import is_valid_assignment, get_clashes

def heuristic(assignment: Dict[str, TimeSlot], courses: List[Course]) -> int:
    """
    Heuristic Evaluation Function.
    Returns estimated cost to reach goal. Lower cost is better.
    Calculates number of clashes strongly weighted.
    """
    clashes_count = len(get_clashes(assignment))
    
    penalty = 0
    for course in courses:
        if course.name in assignment:
            slot = assignment[course.name]
            if course.possible_slots and slot != course.possible_slots[0]:
                penalty += 10 # Encourage picking the earliest/primary choice

    return clashes_count * 1000 + penalty

def solve_greedy_best_first(courses: List[Course]) -> Optional[Dict[str, TimeSlot]]:
    """
    Greedy Best-First Search algorithm implementation to quickly find plausable assignments.
    """
    if not courses:
        return {}

    current = {c.name: c.possible_slots[0] for c in courses if c.possible_slots}
    
    for _ in range(1000): # Hard limit
        h = heuristic(current, courses)
        if h < 1000: # Found conflict-free
            return current
            
        best_neighbor = None
        best_h = float('inf')
        
        for course in courses:
            if not course.possible_slots: continue
            original_slot = current[course.name]
            
            for slot in course.possible_slots:
                if slot == original_slot: continue
                neighbor = current.copy()
                neighbor[course.name] = slot
                neighbor_h = heuristic(neighbor, courses)
                if neighbor_h < best_h:
                    best_h = neighbor_h
                    best_neighbor = neighbor
                    
        if best_neighbor is None or best_h >= h:
            break
        current = best_neighbor

    if is_valid_assignment(current):
        return current
    return None

def solve_a_star(courses: List[Course]) -> Optional[Dict[str, TimeSlot]]:
    """
    A* Search using path cost and heuristic function.
    """
    if not courses:
        return {}
        
    pq = PriorityQueue()
    counter = 0
    pq.put((0, counter, {}))
    
    while not pq.empty():
        _, _, assignment = pq.get()
        
        if len(assignment) == len(courses):
            if is_valid_assignment(assignment):
                return assignment
            continue
            
        next_course = courses[len(assignment)]
        for slot in next_course.possible_slots:
            new_assign = assignment.copy()
            new_assign[next_course.name] = slot
            
            g = len(new_assign)
            h = heuristic(new_assign, courses)
            
            if is_valid_assignment(new_assign):
                counter += 1
                pq.put((g + h, counter, new_assign))
                
    return None
