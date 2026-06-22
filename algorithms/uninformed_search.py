from typing import Dict, List, Optional
from models.course import Course
from models.time_slot import TimeSlot
from models.csp import is_valid_assignment

def solve_bfs(courses: List[Course]) -> Optional[Dict[str, TimeSlot]]:
    """
    Breadth-First Search to find a clash-free assignment.
    Explores all combinations layer by layer.
    """
    if not courses:
        return {}
    
    queue = [{}] # Queue of partial assignments
    
    while queue:
        assignment = queue.pop(0)
        
        if len(assignment) == len(courses):
            if is_valid_assignment(assignment):
                return assignment
            continue
            
        next_course = courses[len(assignment)]
        for slot in next_course.possible_slots:
            new_assign = assignment.copy()
            new_assign[next_course.name] = slot
            # Prune invalid paths early
            if is_valid_assignment(new_assign):
                queue.append(new_assign)
                
    return None

def solve_dfs(courses: List[Course]) -> Optional[Dict[str, TimeSlot]]:
    """
    Depth-First Search (Backtracking) to find a clash-free assignment.
    """
    def backtrack(assignment: Dict[str, TimeSlot]) -> Optional[Dict[str, TimeSlot]]:
        if len(assignment) == len(courses):
            return assignment
            
        next_course = courses[len(assignment)]
        for slot in next_course.possible_slots:
            assignment[next_course.name] = slot
            if is_valid_assignment(assignment):
                result = backtrack(assignment)
                if result:
                    return result
            del assignment[next_course.name]
        return None
        
    return backtrack({})
