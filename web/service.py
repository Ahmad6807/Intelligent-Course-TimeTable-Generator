"""Adapter between the web API and the project's existing solvers.

The desktop application solves one day at a time and keys an assignment by
course name. The web version keeps that model: each course entry belongs to a
day, every entry gets the requested start time as its preferred slot plus a few
nearby alternative starts on the same day, and the unchanged solvers from
``algorithms/`` and ``optimization/`` find a clash-free arrangement per day.
"""

import csv
import io
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from algorithms.genetic_algorithm import run_ga
from algorithms.hill_climbing import hill_climbing
from algorithms.informed_search import solve_a_star, solve_greedy_best_first
from algorithms.local_beam_search import local_beam_search
from algorithms.simulated_annealing import simulated_annealing
from algorithms.uninformed_search import solve_bfs, solve_dfs
from models.course import Course
from models.csp import get_clashes, is_valid_assignment
from models.time_slot import TimeSlot
from optimization.optimizer import optimize_schedule
from utils.constants import (
    DAYS_OF_WEEK,
    GA_GENERATIONS,
    GA_POPULATION_SIZE,
    HC_MAX_ITERATIONS,
    SA_COOLING_RATE,
    SA_INITIAL_TEMP,
)
from utils.time_utils import minutes_to_time, time_to_minutes

# Scheduling window used to derive alternative start times for a course.
DAY_START_MINUTES = 8 * 60
DAY_END_MINUTES = 20 * 60
SLOT_STEP_MINUTES = 30
MAX_ALTERNATIVES = 5

ALGORITHMS: List[Dict[str, str]] = [
    {
        "id": "auto",
        "name": "Auto pipeline",
        "description": "GA, then hill climbing, simulated annealing and search fallbacks.",
    },
    {
        "id": "genetic",
        "name": "Genetic Algorithm",
        "description": "Evolves a population of timetables towards a clash-free week.",
    },
    {
        "id": "hill-climbing",
        "name": "Hill Climbing",
        "description": "Moves one course at a time to the best neighbouring slot.",
    },
    {
        "id": "simulated-annealing",
        "name": "Simulated Annealing",
        "description": "Accepts some worse moves early so it can escape local optima.",
    },
    {
        "id": "greedy",
        "name": "Greedy Best-First",
        "description": "Expands the most promising partial schedule first.",
    },
    {
        "id": "astar",
        "name": "A* Search",
        "description": "Path-cost search with the clash heuristic.",
    },
    {
        "id": "bfs",
        "name": "Breadth-First Search",
        "description": "Explores every assignment layer by layer, bounded by a state cap.",
    },
    {
        "id": "dfs",
        "name": "Depth-First Search",
        "description": "Backtracking search, bounded by a state cap.",
    },
    {
        "id": "beam",
        "name": "Local Beam Search",
        "description": "Keeps several promising schedules in parallel.",
    },
]

ALGORITHM_IDS = {item["id"] for item in ALGORITHMS}


def _primary_assignment(courses: List[Course]) -> Dict[str, TimeSlot]:
    return {c.name: c.possible_slots[0] for c in courses if c.possible_slots}


def candidate_starts(start: int, duration: int) -> List[int]:
    """Return the requested start plus spread-out alternative starts.

    The alternatives avoid overlapping the requested slot, so they walk across
    the day (including back-to-back slots) instead of clustering around it.
    That keeps the search space small enough for the bounded solvers while still
    giving them room to move a class.
    """
    latest = DAY_END_MINUTES - duration
    if latest < DAY_START_MINUTES:
        return []
    start = min(max(start, DAY_START_MINUTES), latest)

    alternatives = sorted(
        (minute for minute in range(DAY_START_MINUTES, latest + 1, SLOT_STEP_MINUTES) if minute != start),
        key=lambda minute: (abs(minute - start), minute),
    )

    picked = [start]
    for minute in alternatives:
        if all(abs(minute - other) >= duration for other in picked):
            picked.append(minute)
        if len(picked) > MAX_ALTERNATIVES:
            break

    return picked


def _entry_key(entry: Dict, taken: set) -> str:
    """Unique solver key for a course, so duplicate names never collide."""
    base = (entry.get("code") or entry.get("name") or "Course").strip().upper()
    key = base
    suffix = 2
    while key in taken:
        key = f"{base} ({suffix})"
        suffix += 1
    return key


def build_day_courses(entries: List[Dict]) -> Tuple[List[Course], Dict[str, Dict], Dict[str, str]]:
    """Turn stored course entries into solver courses for one day.

    Returns the courses, a key -> entry map and a key -> left-out reason map.
    """
    courses: List[Course] = []
    key_to_entry: Dict[str, Dict] = {}
    key_to_reason: Dict[str, str] = {}
    taken: set = set()

    for entry in entries:
        key = _entry_key(entry, taken)
        taken.add(key)
        key_to_entry[key] = entry

        duration = int(entry["duration"])
        starts = candidate_starts(time_to_minutes(entry["time"]), duration)
        if not starts:
            key_to_reason[key] = (
                f"A {duration}-minute class does not fit inside the "
                f"{minutes_to_time(DAY_START_MINUTES)}-{minutes_to_time(DAY_END_MINUTES)} "
                "scheduling window."
            )
            continue

        slots = [TimeSlot(start, start + duration, entry["room"]) for start in starts]
        courses.append(Course(name=key, possible_slots=slots))

    return courses, key_to_entry, key_to_reason


def _run_algorithm(algorithm: str, courses: List[Course]) -> Optional[Dict[str, TimeSlot]]:
    """Dispatch to the existing solver implementations."""
    if algorithm == "auto":
        return optimize_schedule(courses)
    if algorithm == "genetic":
        return run_ga(courses, pop_size=GA_POPULATION_SIZE, generations=GA_GENERATIONS)
    if algorithm == "hill-climbing":
        return hill_climbing(courses, _primary_assignment(courses), max_iterations=HC_MAX_ITERATIONS)
    if algorithm == "simulated-annealing":
        return simulated_annealing(
            courses,
            _primary_assignment(courses),
            initial_temp=SA_INITIAL_TEMP,
            cooling_rate=SA_COOLING_RATE,
        )
    if algorithm == "greedy":
        return solve_greedy_best_first(courses)
    if algorithm == "astar":
        return solve_a_star(courses)
    if algorithm == "bfs":
        return solve_bfs(courses)
    if algorithm == "dfs":
        return solve_dfs(courses)
    if algorithm == "beam":
        return local_beam_search(courses)
    raise ValueError(f"Unknown algorithm: {algorithm}")


def _placed_by_key(assignment: Optional[Dict[str, TimeSlot]],
                   courses: List[Course]) -> Dict[str, TimeSlot]:
    """Accept a solver result only if it covers every schedulable course and is clash-free."""
    if not assignment or not is_valid_assignment(assignment):
        return {}
    expected = {course.name for course in courses}
    if not expected.issubset(assignment):
        return {}
    return assignment


def _partial_placement(courses: List[Course]) -> Tuple[Dict[str, TimeSlot], List[Course]]:
    """Place as many courses as possible when the chosen solver finds nothing.

    Courses with the fewest options go first; each one is committed only if the
    repository's own DFS can still arrange the set without clashes.
    """
    placed: List[Course] = []
    dropped: List[Course] = []
    assignment: Dict[str, TimeSlot] = {}

    for course in sorted(courses, key=lambda c: (len(c.possible_slots), c.name)):
        candidate = solve_dfs(placed + [course])
        if candidate and is_valid_assignment(candidate):
            placed.append(course)
            assignment = candidate
        else:
            dropped.append(course)

    return assignment, dropped


def _solve_day(entries: List[Dict], algorithm: str) -> Dict:
    courses, key_to_entry, reasons = build_day_courses(entries)

    assignment = _placed_by_key(_run_algorithm(algorithm, courses), courses) if courses else {}
    dropped: List[Course] = []

    if courses and not assignment:
        assignment, dropped = _partial_placement(courses)

    placed_keys = set(assignment)
    unscheduled = []
    reported_ids = set()

    def report(key: str, reason: str) -> None:
        entry = key_to_entry[key]
        if entry["id"] in reported_ids:
            return
        reported_ids.add(entry["id"])
        unscheduled.append(
            {
                "id": entry["id"],
                "code": entry["code"],
                "name": entry["name"],
                "day": entry["day"],
                "reason": reason,
            }
        )

    for key, reason in reasons.items():
        report(key, reason)

    for course in dropped:
        report(
            course.name,
            "No clash-free slot on this day: all "
            f"{len(course.possible_slots)} candidate start times collide "
            "with the courses already placed.",
        )

    for key in key_to_entry:
        if key not in placed_keys:
            report(key, "Not placed by the selected algorithm.")

    entries_out = []
    for key, slot in assignment.items():
        entry = key_to_entry[key]
        preferred = slot.start == time_to_minutes(entry["time"])
        entries_out.append(
            {
                "id": entry["id"],
                "code": entry["code"],
                "name": entry["name"],
                "teacher": entry["teacher"],
                "room": entry["room"],
                "day": entry["day"],
                "start": slot.start,
                "end": slot.end,
                "start_label": minutes_to_time(slot.start),
                "end_label": minutes_to_time(slot.end),
                "preferred": preferred,
            }
        )

    entries_out.sort(key=lambda item: (item["start"], item["code"]))
    return {"schedule": entries_out, "unscheduled": unscheduled, "assignment": assignment}


def solve_week(courses: List[Dict], algorithm: str = "auto") -> Dict:
    """Build a full weekly result from stored course entries."""
    if algorithm not in ALGORITHM_IDS:
        raise ValueError(f"Unknown algorithm: {algorithm}")

    by_day: Dict[str, List[Dict]] = {day: [] for day in DAYS_OF_WEEK}
    for course in courses:
        by_day.setdefault(course["day"], []).append(course)

    schedule: List[Dict] = []
    unscheduled: List[Dict] = []
    clashes: List[Dict] = []
    days_used = 0

    for day in DAYS_OF_WEEK:
        entries = by_day.get(day) or []
        if not entries:
            continue

        result = _solve_day(entries, algorithm)
        schedule.extend(result["schedule"])
        unscheduled.extend(result["unscheduled"])

        assignment = result["assignment"]
        if assignment:
            days_used += 1
            key_to_entry = {}
            taken: set = set()
            for entry in entries:
                key = _entry_key(entry, taken)
                taken.add(key)
                key_to_entry[key] = entry
            for first, second in get_clashes(assignment):
                first_entry = key_to_entry.get(first, {})
                second_entry = key_to_entry.get(second, {})
                clashes.append(
                    {
                        "day": day,
                        "courses": [first_entry.get("name", first), second_entry.get("name", second)],
                    }
                )

    schedule.sort(key=lambda item: (DAYS_OF_WEEK.index(item["day"]), item["start"], item["code"]))

    return {
        "algorithm": algorithm,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "schedule": schedule,
        "unscheduled": unscheduled,
        "stats": {
            "courses_total": len(courses),
            "courses_placed": len(schedule),
            "courses_left_out": len(unscheduled),
            "clash_count": len(clashes),
            "clashes": clashes,
            "days_used": days_used,
            "preferred_slots": sum(1 for item in schedule if item["preferred"]),
        },
    }


CSV_COLUMNS = ["Day", "Code", "Course", "Teacher", "Room", "Start", "End"]


def result_to_csv(result: Dict) -> str:
    """Render a generated weekly result as CSV text."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    for item in result.get("schedule", []):
        writer.writerow(
            [
                item["day"],
                item["code"],
                item["name"],
                item["teacher"],
                item["room"],
                item["start_label"],
                item["end_label"],
            ]
        )
    return buffer.getvalue()
