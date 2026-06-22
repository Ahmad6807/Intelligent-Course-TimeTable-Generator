import tkinter as tk
from tkinter import ttk, messagebox
from utils.time_utils import time_to_minutes
from models.course import Course
from models.time_slot import TimeSlot
from utils.constants import TIME_FORMAT

class CourseInputFrame(ttk.Frame):
    def __init__(self, parent, on_add_callback):
        super().__init__(parent)
        self.on_add_callback = on_add_callback
        
        # Course Name
        tk.Label(self, text="Course Name:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.name_entry = tk.Entry(self)
        self.name_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # Start Time
        tk.Label(self, text="Start Time (HH:MM):").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.start_entry = tk.Entry(self)
        self.start_entry.grid(row=1, column=1, padx=5, pady=5)
        
        # End Time
        tk.Label(self, text="End Time (HH:MM):").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        self.end_entry = tk.Entry(self)
        self.end_entry.grid(row=2, column=1, padx=5, pady=5)
        
        # Room
        tk.Label(self, text="Room:").grid(row=3, column=0, padx=5, pady=5, sticky="e")
        self.room_entry = tk.Entry(self)
        self.room_entry.grid(row=3, column=1, padx=5, pady=5)
        
        # Add Button
        self.add_btn = ttk.Button(self, text="Add Course", command=self._on_add)
        self.add_btn.grid(row=4, column=0, columnspan=2, pady=10)
        
    def _on_add(self):
        name = self.name_entry.get().strip()
        start_str = self.start_entry.get().strip()
        end_str = self.end_entry.get().strip()
        room = self.room_entry.get().strip()
        
        if not name or not start_str or not end_str or not room:
            messagebox.showerror("Error", "All fields are required.")
            return
            
        try:
            start_min = time_to_minutes(start_str)
            end_min = time_to_minutes(end_str)
            if start_min >= end_min:
                messagebox.showerror("Error", "Start time must be before end time.")
                return
                
            slot = TimeSlot(start=start_min, end=end_min, room=room)
            course = Course(name=name)
            course.possible_slots.append(slot)
            
            self.on_add_callback(course)
            
            # Clear entries
            self.name_entry.delete(0, tk.END)
            self.start_entry.delete(0, tk.END)
            self.end_entry.delete(0, tk.END)
            self.room_entry.delete(0, tk.END)
            
            self.name_entry.focus()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
