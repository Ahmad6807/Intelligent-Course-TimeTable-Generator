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
├── web/                   # Browser version (FastAPI API + single-page UI)
│   ├── app.py             # JSON API and static file serving
│   ├── service.py         # Per-day scheduling with the existing solvers
│   ├── store.py           # In-memory courses and sample week
│   ├── static/            # index.html, styles.css, app.js (no build step)
│   ├── test_api.py        # API tests
│   └── run.py             # "python -m web.run"
├── main.py                # Desktop application entry point
├── requirements.txt
├── requirements-web.txt   # Optional web version dependencies
├── test_algorithms.py     # Desktop and solver test suite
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

## Web Version

The same solvers are available in the browser. A small FastAPI server keeps the
course list in memory, schedules one day at a time with the unchanged code from
`algorithms/` and `optimization/`, and serves a single-page UI from
`web/static/` (plain HTML, CSS and JavaScript, no build step and no npm).

Install the optional web dependencies and start the server:

```bash
python -m pip install -r requirements-web.txt
python -m web.run                # http://127.0.0.1:8000
# or: python -m uvicorn web.app:app --reload --port 8000
```

Open <http://127.0.0.1:8000>. The sample week is preloaded: add or remove
courses (code, name, teacher, room, day, start time, duration), pick an
algorithm, press **Generate timetable**, review the weekly grid, any classes
left out and why, then use **Download CSV** to export the schedule.

JSON API:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/courses` | List the stored courses. |
| `POST` | `/api/courses` | Add a course (`code`, `name`, `teacher`, `room`, `day`, `time`, `duration`). |
| `DELETE` | `/api/courses/{id}` | Remove one course. |
| `DELETE` | `/api/courses` | Remove every course. |
| `POST` | `/api/courses/samples` | Restore the sample week. |
| `GET` | `/api/algorithms` | List the available algorithms. |
| `POST` | `/api/generate` | Generate the week for `{"algorithm": "auto"}` (or `genetic`, `hill-climbing`, `simulated-annealing`, `greedy`, `astar`, `bfs`, `dfs`, `beam`) and return the schedule, stats, clashes and unscheduled courses. |
| `GET` | `/api/result` | Return the most recently generated result. |
| `GET` | `/api/export.csv` | Download the generated timetable as CSV. |

Each course is scheduled on its day at the requested start time when possible;
the server also offers nearby spread-out start times so a solver can move a
class out of a clash. Times must fit between 08:00 and 20:00.

The web server is a Python process, so deploy it to any Python host (Render,
Railway, Fly.io, a VPS) with:

```bash
uvicorn web.app:app --host 0.0.0.0 --port $PORT
```

## Tests

The suite runs with or without pytest:

```bash
python -m pytest test_algorithms.py -q   # if pytest is installed
python test_algorithms.py                # no dependencies needed
```

It covers time parsing, slot overlap rules, clash detection, every solver, the
optimiser pipeline, the genetic algorithm's handling of courses without slots,
CSV export (including the empty case) and a GUI import smoke test. The GUI tests
skip automatically when Tkinter or a display is unavailable. The web API tests
in `web/test_api.py` are collected by the same command and need
`requirements-web.txt`.

## Troubleshooting

*   `ModuleNotFoundError: No module named 'tkinter'` - install the Tk package for
    your platform (see *Requirements*).
*   `no display name and no $DISPLAY environment variable` - the app needs a
    graphical session; it cannot run over a plain SSH terminal.
*   Running from another directory - `main.py` adds the project root to
    `sys.path`, so `python /path/to/project/main.py` works too.
