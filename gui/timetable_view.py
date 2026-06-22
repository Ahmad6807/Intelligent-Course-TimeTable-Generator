import tkinter as tk
from tkinter import ttk
from typing import List
from models.day_schedule import DaySchedule
from utils.time_utils import minutes_to_time

class TimetableView(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        
        columns = ("Day", "Course", "Start", "End", "Room")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center")
            
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
    def populate(self, days: List[DaySchedule]):
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for day in days:
            if not day.assignment:
                continue
            for course_name, slot in day.assignment.items():
                self.tree.insert("", tk.END, values=(
                    day.day_name,
                    course_name,
                    minutes_to_time(slot.start),
                    minutes_to_time(slot.end),
                    slot.room
                ))
