# Intelligent Course Timetable Generator

A Python-based desktop application designed to generate clash-free weekly course timetables. This project leverages an array of Artificial Intelligence search and optimization algorithms to effectively schedule courses, handle conflicts, and provide optimal alternative slots.

## Features

*   **Interactive Input**: Add courses and define their preferred time slots and room according to preference.
*   **Intelligent Overlap Detection**: Automatically detect scheduling clashes using Constraint Satisfaction constraints.
*   **Clash Resolution**: Interactive dialog suggestions to resolve overlaps with alternative time slots.
*   **Advanced Optimization**: Finds the optimal, clash-free schedule taking multiple variables into account.
*   **Weekly View**: Clean and organized overview of the final schedule.
*   **Export Data**: Export the optimized timetable directly to a CSV file for easy sharing and printing.

## AI Algorithms Implemented

This project extensively applies theoretical AI concepts to solve complex real-world scheduling:

*   **Constraint Satisfaction Logic**: Identifies domains, variables, and constraints for overlap detection.
*   **Genetic Algorithm (GA)**: Serving as the main optimizer to evolve populations of valid timetables.
*   **Minimax with Alpha-Beta Pruning**: Used to assess scenarios and recommend the best alternative time slots when conflicts occur.
*   **Local Search (Hill Climbing & Simulated Annealing)**: Refines schedules iteratively and escapes local optima to find an optimal timetable.
*   **Informed Search (A* & Greedy Best-First)**: Heuristic initialization for faster routing to valid schedule states.
*   **Uninformed Search (BFS and DFS)**: Reliable fallback solvers ensuring complete exploration of the state-space.
*   **Local Beam Search**: Maintains $k$ states to explore multiple advantageous schedule branches concurrently.

## Project Structure

```
├── algorithms/                 # AI search and optimization implementations
│   ├── genetic_algorithm.py
│   ├── hill_climbing.py
│   ├── informed_search.py
│   ├── local_beam_search.py
│   ├── minimax.py
│   ├── simulated_annealing.py
│   └── uninformed_search.py
├── gui/                        # Tkinter graphical user interface components
│   ├── clash_dialog.py
│   ├── course_input_frame.py
│   ├── main_window.py
│   └── timetable_view.py
├── models/                     # Data structures (Course, Slots, CSP models)
├── optimization/               # Main optimization pipeline orchestrator
├── utils/                      # Helper scripts (file exported, time parser)
├── main.py                     # Application entry point
└── test_algorithms.py          # Unit tests for AI modules
```

## How to Run

### Prerequisites
*   Python 3.8+
*   Standard library modules (Tkinter is built-in with standard Python installations)

### Execution
1.  Clone this repository or download the source code.
2.  Navigate to the project root directory.
3.  Run the main script:

```bash
python main.py
```

## Usage Instructions

1.  **Select a Day**: Use the "Previous Day" and "Next Day" buttons in the "Day Setup" tab.
2.  **Add Courses**: Fill out the course information (Name, Start/End times, Room) and add them to the day.
3.  **Finalize**: Click "Finalize & Optimize Day".
4.  **Resolve Conflicts**: If there are clashes, a dialog will appear prompting you to accept alternative options.
5.  **View Schedule**: Check the "Weekly Timetable" tab to review your updated schedule.
6.  **Export**: Click `File > Export to CSV` to save your final schedule.
