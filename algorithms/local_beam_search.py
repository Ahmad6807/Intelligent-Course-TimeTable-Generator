from typing import Dict, List, Optional
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic

def local_beam_search(courses: List[Course], k: int = 5, max_iterations: int = 100) -> Optional[Dict[str, TimeSlot]]:
    """
    Local Beam Search algorithm.
    Keeps track of k states and explores successors.
    """
    if not courses:
        return {}

    start_state = {c.name: c.possible_slots[0] for c in courses if c.possible_slots}
    states = [start_state]
    
    for _ in range(max_iterations):
        all_successors = []
        
        for state in states:
            if heuristic(state, courses) < 1000:
                return state
                
        for state in states:
            for course in courses:
                if not course.possible_slots:
                    continue
                current_slot = state.get(course.name)
                for slot in course.possible_slots:
                    if slot != current_slot:
                        neighbor = state.copy()
                        neighbor[course.name] = slot
                        all_successors.append(neighbor)
                        
        if not all_successors:
            break
            
        all_successors.sort(key=lambda s: heuristic(s, courses))
        
        unique_successors = []
        seen = set()
        for succ in all_successors:
            # Create a simple hash representation of the assignment
            h_val = tuple(succ.get(c.name).start if succ.get(c.name) else 0 for c in courses)
            if h_val not in seen:
                seen.add(h_val)
                unique_successors.append(succ)
                
        states = unique_successors[:k]
        
    if states:
        states.sort(key=lambda s: heuristic(s, courses))
        return states[0]
    return None
