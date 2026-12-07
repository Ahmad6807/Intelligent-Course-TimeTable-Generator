"""Test suite for the Intelligent Course Timetable Generator.

The suite runs both ways:

    python -m pytest test_algorithms.py -q
    python test_algorithms.py

The plain runner prints PASS/SKIP/FAIL per test and exits non-zero on failure.
"""

import csv
import os
import random
import sys
import tempfile
import traceback
import unittest

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from models.course import Course
from models.csp import get_clashes, is_valid_assignment
from models.time_slot import TimeSlot
from optimization.optimizer import optimize_schedule
from algorithms.genetic_algorithm import GAOptimizer, run_ga
from algorithms.hill_climbing import hill_climbing
from algorithms.informed_search import (
    heuristic,
    solve_a_star,
    solve_greedy_best_first,
)
from algorithms.local_beam_search import local_beam_search
from algorithms.minimax import evaluate_slot_minimax, get_best_alternative
from algorithms.simulated_annealing import simulated_annealing
from algorithms.uninformed_search import solve_bfs, solve_dfs
from utils.file_utils import export_timetable_to_csv
from utils.time_utils import minutes_to_time, time_to_minutes


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def slot(start, end, room="101"):
    """Build a TimeSlot from forgiving clock strings."""
    return TimeSlot(time_to_minutes(start), time_to_minutes(end), room)


def assert_raises(exception_type, func, *args, **kwargs):
    """Small stand-in for pytest.raises so plain python runs the same tests."""
    try:
        func(*args, **kwargs)
    except exception_type as exc:
        return exc
    except Exception as exc:  # pragma: no cover - wrong exception type
        raise AssertionError(
            f"Expected {exception_type.__name__}, got {type(exc).__name__}: {exc}"
        )
    raise AssertionError(f"Expected {exception_type.__name__} to be raised")


def unique_solution_courses():
    """Courses whose only clash-free schedule is Math 09:00, Physics 10:30, Chemistry 12:00."""
    return [
        Course("Math", [slot("09:00", "10:00", "101")]),
        Course("Physics", [slot("09:30", "10:30", "102"), slot("10:30", "11:30", "102")]),
        Course("Chemistry", [slot("11:00", "12:00", "103"), slot("12:00", "13:00", "103")]),
    ]


def primary_assignment(courses):
    return {c.name: c.possible_slots[0] for c in courses if c.possible_slots}


def two_course_clash():
    """Math and Physics clash on the primary slots; one move fixes it."""
    return [
        Course("Math", [slot("09:00", "10:00", "101")]),
        Course("Physics", [slot("09:30", "10:30", "102"), slot("10:30", "11:30", "102")]),
    ]


def unsatisfiable_courses():
    """Physics only has a slot that overlaps Math: no clash-free schedule."""
    return [
        Course("Math", [slot("09:00", "10:00", "101")]),
        Course("Physics", [slot("09:30", "10:30", "101")]),
    ]


# --------------------------------------------------------------------------- #
# Time parsing
# --------------------------------------------------------------------------- #

def test_time_parsing_canonical():
    assert time_to_minutes("00:00") == 0
    assert time_to_minutes("09:05") == 9 * 60 + 5
    assert time_to_minutes("14:00") == 14 * 60
    assert time_to_minutes("23:59") == 23 * 60 + 59


def test_time_parsing_forgiving():
    # The GUI hands over whatever the user typed.
    assert time_to_minutes("9:00") == 9 * 60
    assert time_to_minutes(" 14:00 ") == 14 * 60
    assert time_to_minutes("1400") == 14 * 60
    assert time_to_minutes("930") == 9 * 60 + 30
    assert time_to_minutes(" 9 : 05 ") == 9 * 60 + 5


def test_time_parsing_rejects_nonsense():
    for bad in ["", "   ", "abc", "24:00", "12:60", "12:5:3", "-1:00", "99", "12000", "12:ab", None]:
        error = assert_raises(ValueError, time_to_minutes, bad)
        assert "Invalid time" in str(error), (bad, str(error))


def test_minutes_to_time_round_trip():
    assert minutes_to_time(0) == "00:00"
    assert minutes_to_time(545) == "09:05"
    assert minutes_to_time(1439) == "23:59"
    assert minutes_to_time(time_to_minutes("9:00")) == "09:00"
    assert_raises(ValueError, minutes_to_time, 1440)
    assert_raises(ValueError, minutes_to_time, -1)


# --------------------------------------------------------------------------- #
# Models and heuristic
# --------------------------------------------------------------------------- #

def test_time_slot_overlaps():
    nine = slot("09:00", "10:00")

    assert nine.overlaps(slot("09:30", "10:30"))
    assert slot("09:30", "10:30").overlaps(nine)
    assert nine.overlaps(slot("09:00", "10:00"))
    assert slot("09:15", "09:45").overlaps(nine)  # contained
    assert nine.overlaps(slot("08:00", "11:00"))  # containing

    # Touching slots must not collide: 09:00-10:00 and 10:00-11:00 are adjacent.
    assert not nine.overlaps(slot("10:00", "11:00"))
    assert not slot("10:00", "11:00").overlaps(nine)
    assert not nine.overlaps(slot("11:00", "12:00"))


def test_csp_detects_clashes():
    clashing = {
        "Math": slot("09:00", "10:00", "101"),
        "Physics": slot("09:30", "10:30", "102"),
    }
    assert not is_valid_assignment(clashing)
    assert get_clashes(clashing) == [("Math", "Physics")]

    clean = {
        "Math": slot("09:00", "10:00", "101"),
        "Physics": slot("10:00", "11:00", "102"),
    }
    assert is_valid_assignment(clean)
    assert get_clashes(clean) == []


def test_heuristic_weights_clashes_and_penalty():
    courses = unique_solution_courses()

    primary = primary_assignment(courses)
    assert len(get_clashes(primary)) == 1
    assert heuristic(primary, courses) == 1000  # one clash, no slot penalty

    moved = dict(primary)
    moved["Physics"] = courses[1].possible_slots[1]
    moved["Chemistry"] = courses[2].possible_slots[1]
    assert is_valid_assignment(moved)
    assert heuristic(moved, courses) == 20  # clash-free, two non-preferred slots

    two = [
        Course("Math", [slot("09:00", "10:00", "101")]),
        Course("Physics", [slot("10:00", "11:00", "102"), slot("11:00", "12:00", "102")]),
    ]
    assert heuristic(primary_assignment(two), two) == 0
    one_moved = dict(primary_assignment(two))
    one_moved["Physics"] = two[1].possible_slots[1]
    assert is_valid_assignment(one_moved)
    assert heuristic(one_moved, two) == 10


# --------------------------------------------------------------------------- #
# Solvers
# --------------------------------------------------------------------------- #

def test_solvers_return_clash_free_assignments():
    solvers = [
        ("greedy best-first", solve_greedy_best_first),
        ("A*", solve_a_star),
        ("BFS", solve_bfs),
        ("DFS", solve_dfs),
        ("local beam search", local_beam_search),
    ]
    for name, solver in solvers:
        result = solver(unique_solution_courses())
        assert result is not None, f"{name} returned None for a solvable day"
        assert is_valid_assignment(result), f"{name} returned a clashing assignment"
        assert set(result) == {"Math", "Physics", "Chemistry"}, name


def test_greedy_best_first_changes_two_courses():
    # Regression: a single move from the primary assignment cannot fix this,
    # so the old greedy implementation returned None.
    courses = unique_solution_courses()
    result = solve_greedy_best_first(courses)

    assert result is not None
    assert is_valid_assignment(result)
    assert result["Physics"] == courses[1].possible_slots[1]
    assert result["Chemistry"] == courses[2].possible_slots[1]


def test_local_search_removes_clashes():
    random.seed(1234)
    courses = two_course_clash()
    primary = primary_assignment(courses)
    assert not is_valid_assignment(primary)

    hill_result = hill_climbing(courses, primary, max_iterations=200)
    assert is_valid_assignment(hill_result)
    assert heuristic(hill_result, courses) <= heuristic(primary, courses)

    annealed = simulated_annealing(courses, primary, initial_temp=50.0, cooling_rate=0.9)
    assert is_valid_assignment(annealed)
    assert heuristic(annealed, courses) <= heuristic(primary, courses)


def test_unsatisfiable_input_returns_none():
    for name, solver in [
        ("greedy best-first", solve_greedy_best_first),
        ("A*", solve_a_star),
        ("BFS", solve_bfs),
        ("DFS", solve_dfs),
        ("local beam search", local_beam_search),
    ]:
        assert solver(unsatisfiable_courses()) is None, name

    assert optimize_schedule(unsatisfiable_courses()) is None


def test_empty_input():
    for solver in (
        solve_greedy_best_first,
        solve_a_star,
        solve_bfs,
        solve_dfs,
        local_beam_search,
        optimize_schedule,
    ):
        assert solver([]) == {}


def test_ga_handles_course_without_slots():
    courses = [
        Course("Math", [slot("09:00", "10:00", "101")]),
        Course("Ghost", []),
    ]
    result = run_ga(courses, pop_size=20, generations=20)

    assert result is not None
    assert None not in result.values()
    assert "Ghost" not in result
    assert is_valid_assignment(result)


def test_ga_crossover_never_injects_none():
    random.seed(4321)
    courses = [
        Course("A", [slot("09:00", "10:00", "101"), slot("10:00", "11:00", "101")]),
        Course("B", [slot("09:00", "10:00", "102")]),
        Course("Slotless", []),
    ]
    optimizer = GAOptimizer(courses, pop_size=4, generations=2, crossover_rate=1.0)

    parent1 = {"A": courses[0].possible_slots[0], "B": courses[1].possible_slots[0]}
    parent2 = {"A": courses[0].possible_slots[1]}

    course_slots = {c.name: list(c.possible_slots) for c in courses}

    for _ in range(50):
        for child in optimizer._crossover(parent1, parent2):
            assert "Slotless" not in child
            for name, value in child.items():
                assert value is not None, f"{name} was assigned None by crossover"
                assert isinstance(value, TimeSlot), name
                assert any(value == allowed for allowed in course_slots[name]), (name, value)

    for _ in range(20):
        individual = optimizer._create_individual()
        assert all(value is not None for value in individual.values())
        optimizer._mutate(individual)
        assert all(value is not None for value in individual.values())


def test_optimizer_pipeline_returns_best_schedule():
    courses = unique_solution_courses()
    result = optimize_schedule(courses)

    expected = {
        "Math": courses[0].possible_slots[0],
        "Physics": courses[1].possible_slots[1],
        "Chemistry": courses[2].possible_slots[1],
    }
    assert result == expected
    assert is_valid_assignment(result)
    assert heuristic(result, courses) == 20


def test_optimizer_keeps_primary_slots_when_possible():
    courses = [
        Course("Math", [slot("09:00", "10:00", "101")]),
        Course("Physics", [slot("10:00", "11:00", "102")]),
    ]
    result = optimize_schedule(courses)

    assert result == primary_assignment(courses)
    assert heuristic(result, courses) == 0


def test_minimax_scores_against_full_course_list():
    # Regression: the base case scored against the remaining courses only, so
    # the candidate's own slot penalty was invisible (evaluate -> 0).
    physics = Course("Physics", [
        slot("09:00", "10:00", "102"),
        slot("10:30", "11:30", "102"),
    ])

    assert evaluate_slot_minimax(physics.possible_slots[0], physics, [], {}) == 0
    assert evaluate_slot_minimax(physics.possible_slots[1], physics, [], {}) == 10


def test_minimax_recommends_non_clashing_slot():
    math = Course("Math", [slot("09:00", "10:00", "101")])
    physics = Course("Physics", [slot("09:30", "10:30", "102"), slot("10:30", "11:30", "102")])

    best = get_best_alternative(physics, [math], primary_assignment([math]))

    assert best == physics.possible_slots[1], best
    assert is_valid_assignment({"Math": math.possible_slots[0], "Physics": best})


# --------------------------------------------------------------------------- #
# CSV export
# --------------------------------------------------------------------------- #

def test_csv_export_writes_rows():
    rows = [
        {"Day": "Monday", "Course": "Math", "Start": "09:00", "End": "10:00", "Room": "101"},
        {"Day": "Monday", "Course": "Physics", "Start": "10:00", "End": "11:00", "Room": "102"},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "timetable.csv")
        assert export_timetable_to_csv(path, rows) == 2

        with open(path, newline="", encoding="utf-8") as handle:
            written = list(csv.reader(handle))

    assert written[0] == ["Day", "Course", "Start", "End", "Room"]
    assert len(written) == 3
    assert written[1][1] == "Math"


def test_csv_export_empty_still_writes_header():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "empty.csv")
        assert export_timetable_to_csv(path, []) == 0

        with open(path, newline="", encoding="utf-8") as handle:
            written = list(csv.reader(handle))

    assert written == [["Day", "Course", "Start", "End", "Room"]]


def test_csv_export_missing_directory_raises():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "does-not-exist", "timetable.csv")
        error = assert_raises(OSError, export_timetable_to_csv, path, [])
        assert "does not exist" in str(error)


# --------------------------------------------------------------------------- #
# GUI smoke test
# --------------------------------------------------------------------------- #

def test_gui_main_window_constructs():
    try:
        import tkinter
    except ImportError as exc:  # pragma: no cover - depends on the machine
        raise unittest.SkipTest(f"tkinter is not installed: {exc}")

    try:
        probe = tkinter.Tk()
    except tkinter.TclError as exc:  # pragma: no cover - depends on the machine
        raise unittest.SkipTest(f"no display available for tkinter: {exc}")
    probe.destroy()

    from gui.clash_dialog import ClashDialog
    from gui.course_input_frame import CourseInputFrame
    from gui.main_window import MainWindow
    from gui.timetable_view import TimetableView

    assert MainWindow and ClashDialog and CourseInputFrame and TimetableView

    window = MainWindow()
    try:
        window.update_idletasks()
        assert window.title() == "Intelligent Course Timetable Generator"
        assert len(window.weekly_timetable.days) == 7
    finally:
        window.destroy()


# --------------------------------------------------------------------------- #
# Plain-python runner
# --------------------------------------------------------------------------- #

def main():
    tests = [
        (name, obj)
        for name, obj in sorted(globals().items())
        if name.startswith("test_") and callable(obj)
    ]

    passed = skipped = failed = 0
    for name, test in tests:
        try:
            test()
        except unittest.SkipTest as exc:
            skipped += 1
            print(f"SKIP {name}: {exc}")
        except Exception:
            failed += 1
            print(f"FAIL {name}")
            traceback.print_exc()
        else:
            passed += 1
            print(f"PASS {name}")

    print(f"\n{len(tests)} tests: {passed} passed, {skipped} skipped, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
