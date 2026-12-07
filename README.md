# Intelligent Course Timetable Generator

A Python-based desktop application that builds clash-free weekly course
timetables. It combines search and optimisation algorithms to schedule courses,
detect conflicts, propose alternative time slots and export the final schedule.

## Features

*   **Interactive input**: add courses with a name, start/end time and room, per
    day of the week.
*   **Clash detection**: every overlap of two time intervals is reported as a
    conflict (constraint satisfaction).
*   **Clash resolution**: an interactive dialog suggests alternatives and can
    recommend the best option with a minimax search.
*   **Optimisation**: finds a clash-free schedule while preferring each course's
    first-listed (preferred) slot.
*   **Weekly view**: a clean, organised overview of the final schedule.
*   **Export**: writes the finalised timetable to a CSV file.

## Algorithms

*   **Constraint satisfaction logic** - defines domains, variables and clash
    constraints used by every solver.
*   **Genetic Algorithm (GA)** - the main optimiser; evolves populations of
    valid timetables.
*   **Minimax with alpha-beta pruning** - scores alternative slots when a
    conflict has to be resolved.
*   **Hill Climbing and Simulated Annealing** - refine the GA result and escape
    local optima.
*   **Informed search (A\* and greedy best-first)** - heuristic search for fast
    routing to a valid schedule.
*   **Uninformed search (BFS and DFS)** - guaranteed fallback solvers with a
    state limit so the interface cannot hang.
*   **Local beam search** - explores several promising schedules at once.

## Project Structure

```text
.
├── algorithms/            # Search and optimisation implementations
│   ├── __init__.py
│   ├── genetic_algorithm.py
│   ├── hill_climbing.py
│   ├── informed_search.py
│   ├── local_beam_search.py
│   ├── minimax.py
│   ├── simulated_annealing.py
│   └── uninformed_search.py
├── gui/                   # Tkinter user interface
│   ├── __init__.py
│   ├── clash_dialog.py
│   ├── course_input_frame.py
│   ├── main_window.py
│   └── timetable_view.py
├── models/                # Data structures (Course, TimeSlot, CSP models)
│   ├── __init__.py
│   ├── course.py
│   ├── csp.py
│   ├── day_schedule.py
│   ├── time_slot.py
│   └── weekly_timetable.py
├── optimization/          # Optimisation pipeline orchestrator
│   ├── __init__.py
│   └── optimizer.py
├── utils/                 # Helpers (CSV export, time parsing, constants)
│   ├── __init__.py
│   ├── constants.py
│   ├── file_utils.py
│   └── time_utils.py
├── main.py                # Application entry point
├── requirements.txt
├── test_algorithms.py     # Test suite
└── README.md
```

## Requirements

*   Python 3.8 or newer
*   Tkinter (bundled with the official Windows and macOS installers)

On Linux, Tkinter is a separate system package:

```bash
sudo apt install python3-tk        # Debian/Ubuntu
sudo dnf install python3-tkinter   # Fedora/RHEL
sudo pacman -S tk                  # Arch
```

No third-party packages are needed at runtime, so there is nothing to
`pip install` to run the app.

## How to Run

1.  Clone or download this repository.
2.  Open a terminal in the project root.
3.  Start the app:

```bash
python main.py
```

If the window does not appear, see *Troubleshooting* below.

## Usage

1.  **Select a day**: use the "Previous Day" and "Next Day" buttons in the
    "Day Setup" tab.
2.  **Add courses**: enter the course name, start/end time (`HH:MM`, `H:MM` and
    `HHMM` are all accepted) and room, then press "Add Course".
3.  **Finalize**: press "Finalize & Optimize Day".
4.  **Resolve conflicts**: if clashes exist, a dialog appears where you can add
    alternative slots, ask for a recommendation or remove a course.
5.  **Review**: open the "Weekly Timetable" tab for the finalized schedule.
6.  **Export**: `File > Export to CSV` writes the finalized rows to a CSV file.
    A day that has not been finalized yet is not included; the app tells you
    when there is nothing to export.

## Tests

The suite runs with or without pytest:

```bash
python -m pytest test_algorithms.py -q   # if pytest is installed
python test_algorithms.py                # no dependencies needed
```

It covers time parsing, slot overlap rules, clash detection, every solver, the
optimiser pipeline, the genetic algorithm's handling of courses without slots,
CSV export (including the empty case) and a GUI import smoke test. The GUI tests
skip automatically when Tkinter or a display is unavailable.

## Troubleshooting

*   `ModuleNotFoundError: No module named 'tkinter'` - install the Tk package for
    your platform (see *Requirements*).
*   `no display name and no $DISPLAY environment variable` - the app needs a
    graphical session; it cannot run over a plain SSH terminal.
*   Running from another directory - `main.py` adds the project root to
    `sys.path`, so `python /path/to/project/main.py` works too.
