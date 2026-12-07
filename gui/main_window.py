import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os

from models.day_schedule import DaySchedule
from models.weekly_timetable import WeeklyTimetable
from models.csp import get_clashes

from gui.course_input_frame import CourseInputFrame
from gui.clash_dialog import ClashDialog
from gui.timetable_view import TimetableView

from optimization.optimizer import optimize_schedule
from utils.file_utils import export_timetable_to_csv
from utils.time_utils import minutes_to_time
from utils.constants import DAYS_OF_WEEK

class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Intelligent Course Timetable Generator")
        self.geometry("800x600")

        self.weekly_timetable = WeeklyTimetable(days=[DaySchedule(day_name=d) for d in DAYS_OF_WEEK])
        self.current_day_index = 0

        self._create_menu()
        self._create_widgets()
        self._update_day_view()

    def _create_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Export to CSV", command=self._export_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About Algorithms", command=self._show_help)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.config(menu=menubar)

    def _create_widgets(self):
        self.main_container = ttk.Notebook(self)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Day Setup Tab
        self.setup_frame = ttk.Frame(self.main_container)
        self.main_container.add(self.setup_frame, text="Day Setup")

        # Timetable View Tab
        self.view_frame = ttk.Frame(self.main_container)
        self.timetable_view = TimetableView(self.view_frame)
        self.timetable_view.pack(fill=tk.BOTH, expand=True)
        self.main_container.add(self.view_frame, text="Weekly Timetable")

        # Build Setup Frame
        top_frame = ttk.Frame(self.setup_frame)
        top_frame.pack(fill=tk.X, pady=10)

        self.day_label = ttk.Label(top_frame, text="", font=("Arial", 16, "bold"))
        self.day_label.pack(side=tk.LEFT, padx=10)

        self.prev_btn = ttk.Button(top_frame, text="Previous Day", command=self._prev_day)
        self.prev_btn.pack(side=tk.LEFT, padx=5)

        self.next_btn = ttk.Button(top_frame, text="Next Day", command=self._next_day)
        self.next_btn.pack(side=tk.LEFT, padx=5)

        # Course Input
        input_frame = tk.LabelFrame(self.setup_frame, text="Add Course")
        input_frame.pack(fill=tk.X, padx=10, pady=5)

        self.course_input = CourseInputFrame(input_frame, self._on_course_added)
        self.course_input.pack(fill=tk.BOTH, expand=True)

        # Courses List for current day
        list_frame = tk.LabelFrame(self.setup_frame, text="Courses for Day")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("Name", "Time", "Room")
        self.course_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.course_tree.heading(col, text=col)
            self.course_tree.column(col, anchor="center")
        self.course_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Finalize Day Button
        self.finalize_btn = ttk.Button(self.setup_frame, text="Finalize & Optimize Day", command=self._finalize_day)
        self.finalize_btn.pack(pady=10)

    def _update_day_view(self):
        day = self.weekly_timetable.days[self.current_day_index]
        self.day_label.config(text=f"Editing: {day.day_name}")

        self.prev_btn.config(state=tk.NORMAL if self.current_day_index > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_day_index < len(self.weekly_timetable.days) - 1 else tk.DISABLED)

        # Clear tree
        for item in self.course_tree.get_children():
            self.course_tree.delete(item)

        # Repopulate
        for c in day.courses:
            if c.possible_slots:
                slot = c.possible_slots[0]
                self.course_tree.insert("", tk.END, values=(
                    c.name,
                    f"{minutes_to_time(slot.start)}-{minutes_to_time(slot.end)}",
                    slot.room
                ))

    def _on_course_added(self, course):
        day = self.weekly_timetable.days[self.current_day_index]
        day.courses.append(course)
        self._update_day_view()

    def _prev_day(self):
        if self.current_day_index > 0:
            self.current_day_index -= 1
            self._update_day_view()

    def _next_day(self):
        if self.current_day_index < len(self.weekly_timetable.days) - 1:
            self.current_day_index += 1
            self._update_day_view()

    def _finalize_day(self):
        day = self.weekly_timetable.days[self.current_day_index]
        if not day.courses:
            messagebox.showinfo("Info", "No courses to schedule for this day.")
            return

        initial_assignment = {c.name: c.possible_slots[0] for c in day.courses if c.possible_slots}
        clashes = get_clashes(initial_assignment)

        if clashes:
            dialog = ClashDialog(self, day.courses, clashes)
            self.wait_window(dialog)

            if dialog.cancelled:
                messagebox.showinfo("Cancelled", "Optimization cancelled. Please resolve clashes to proceed.")
                return
            else:
                day.courses = dialog.result_courses

        self.update_idletasks()

        # Run optimization
        best_assignment = optimize_schedule(day.courses)

        if best_assignment:
            day.assignment = best_assignment
            messagebox.showinfo("Success", f"Optimal schedule found for {day.day_name}!")
            self.timetable_view.populate(self.weekly_timetable.days)
            self._update_day_view()
        else:
            messagebox.showerror("Failed", "No valid clash-free schedule could be found with the given alternatives. Please add more options.")

    def _export_csv(self):
        filepath = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not filepath:
            return

        data = []
        skipped_courses = []
        for day in self.weekly_timetable.days:
            for c_name, slot in day.assignment.items():
                data.append({
                    'Day': day.day_name,
                    'Course': c_name,
                    'Start': minutes_to_time(slot.start),
                    'End': minutes_to_time(slot.end),
                    'Room': slot.room
                })
            if day.assignment:
                skipped_courses.extend(
                    c.name for c in day.courses if c.name not in day.assignment
                )

        try:
            row_count = export_timetable_to_csv(filepath, data)
        except OSError as exc:
            messagebox.showerror("Export Failed", f"Could not write {filepath}:\n{exc}")
            return

        if row_count == 0:
            messagebox.showinfo(
                "Nothing to Export",
                f"No finalized timetable rows were written to {filepath}.\n"
                "Finalize at least one day before exporting."
            )
            return

        message = f"Exported {row_count} timetable row{'s' if row_count != 1 else ''} to {filepath}."
        if skipped_courses:
            message += (
                "\n\nLeft out of the export (no time slot was assigned): "
                + ", ".join(sorted(set(skipped_courses)))
            )
        messagebox.showinfo("Export Successful", message)

    def _show_help(self):
        help_text = (
            "Intelligent Course Timetable Generator\n\n"
            "This application uses several AI Search and Optimization Algorithms:\n"
            "- Constraint Satisfaction logic for detecting overlaps.\n"
            "- Genetic Algorithm (GA) as the core optimizer.\n"
            "- Minimax with Alpha-Beta Pruning to recommend best alternative slots.\n"
            "- Hill Climbing & Simulated Annealing to refine and escape local optima.\n"
            "- BFS/DFS as fallback solvers.\n"
            "- Greedy Best-First & A* for heuristic initialization.\n"
        )
        messagebox.showinfo("About Algorithms", help_text)
