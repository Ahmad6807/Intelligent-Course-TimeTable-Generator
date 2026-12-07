from typing import Dict, List, Optional
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic


def _full_course_list(current_course, remaining_courses, assignment) -> List[Course]:
    """Every course the heuristic must score: the candidate, the remaining
    courses and anything already sitting in the assignment."""
    full: List[Course] = []
    seen = set()

    for course in list(remaining_courses) + [current_course]:
        if course.name not in seen:
            full.append(course)
            seen.add(course.name)

    for name in assignment:
        if name not in seen:
            full.append(Course(name=name))
            seen.add(name)

    return full


def evaluate_slot_minimax(slot: TimeSlot, current_course: Course, remaining_courses: List[Course], current_assignment: Dict[str, TimeSlot], depth: int = 2) -> float:
    """
    Minimax evaluation with alpha-beta pruning.
    Used for intelligent decision-making to recommend an alternative slot.
    Evaluates slots assuming alternating optimal/pessimistic choices.
    """
    assignment = current_assignment.copy()
    assignment[current_course.name] = slot

    # The heuristic must always see the full course list; scoring against only
    # the remaining courses hides the slot penalty (and the candidate itself).
    all_courses = _full_course_list(current_course, remaining_courses, assignment)

    def minimax(rem_courses: List[Course], assign: Dict[str, TimeSlot], depth_left: int, alpha: float, beta: float, is_max: bool) -> float:
        if depth_left == 0 or not rem_courses:
            return heuristic(assign, all_courses)

        next_course = rem_courses[0]
        rest = rem_courses[1:]

        if is_max:
            # MAX wants to maximize the heuristic cost
            best_val = float('-inf')
            if not next_course.possible_slots:
                return minimax(rest, assign, depth_left - 1, alpha, beta, False)

            for s in next_course.possible_slots:
                new_assign = assign.copy()
                new_assign[next_course.name] = s
                val = minimax(rest, new_assign, depth_left - 1, alpha, beta, False)
                best_val = max(best_val, val)
                alpha = max(alpha, best_val)
                if beta <= alpha: break
            return best_val
        else:
            # MIN wants to minimize the heuristic cost (our actual goal)
            best_val = float('inf')
            if not next_course.possible_slots:
                return minimax(rest, assign, depth_left - 1, alpha, beta, True)

            for s in next_course.possible_slots:
                new_assign = assign.copy()
                new_assign[next_course.name] = s
                val = minimax(rest, new_assign, depth_left - 1, alpha, beta, True)
                best_val = min(best_val, val)
                beta = min(beta, best_val)
                if beta <= alpha: break
            return best_val

    # Minimax search looking to minimize heuristic cost for us
    return minimax(remaining_courses, assignment, depth, float('-inf'), float('inf'), False)


def get_best_alternative(course: Course, remaining_courses: List[Course], current_assignment: Dict[str, TimeSlot]) -> Optional[TimeSlot]:
    """
    Returns the Recommended alternative slot using minimax search strategy.
    """
    if not course.possible_slots:
        return None

    best_slot = None
    best_score = float('inf')

    for slot in course.possible_slots:
        # Depth 2 is enough for lookahead given typical course loads per day
        score = evaluate_slot_minimax(slot, course, remaining_courses, current_assignment, depth=2)
        if score < best_score:
            best_score = score
            best_slot = slot

    return best_slot
