import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Tuple
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.minimax import get_best_alternative
from utils.time_utils import time_to_minutes, minutes_to_time

class ClashDialog(tk.Toplevel):
    def __init__(self, parent, courses: List[Course], clashes: List[Tuple[str, str]]):
        super().__init__(parent)
        self.title("Resolve Scheduling Clashes")
        self.geometry("600x500")
        
        # Deepish copy for isolated edits
        self.courses = {}
        for c in courses:
            c_copy = Course(name=c.name)
            c_copy.possible_slots = list(c.possible_slots)
            self.courses[c.name] = c_copy
            
        self.clashes = clashes
        self.result_courses: List[Course] = []
        self.cancelled = True
        
        lbl = tk.Label(self, text="Clashes Detected!", font=("Arial", 14, "bold"), fg="red")
        lbl.pack(pady=10)
        
        clashes_text = ", ".join([f"{c1} <-> {c2}" for c1, c2 in clashes])
        tk.Label(self, text=f"Conflicts between:\n{clashes_text}").pack(pady=5)
        
        tk.Label(self, text="Please provide alternative time slots or remove courses:").pack(pady=10)

        # Create a notebook for each course involved in a clash
        clashed_course_names = set()
        for c1, c2 in clashes:
            clashed_course_names.add(c1)
            clashed_course_names.add(c2)
            
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.course_frames = {}
        
        for c_name in clashed_course_names:
            course = self.courses[c_name]
            frame = ttk.Frame(self.notebook)
            self.notebook.add(frame, text=c_name)
            
            # Show original slot
            orig_slot = course.possible_slots[0] if course.possible_slots else None
            txt = f"Original: {orig_slot}" if orig_slot else "No slots"
            tk.Label(frame, text=txt).pack(pady=5)
            
            # Listbox for alternatives
            listbox_frame = tk.Frame(frame)
            listbox_frame.pack(fill=tk.X, padx=10, pady=5)
            
            tk.Label(listbox_frame, text="Current Options:").pack(anchor="w")
            listbox = tk.Listbox(listbox_frame, height=4)
            listbox.pack(fill=tk.X)
            for s in course.possible_slots:
                listbox.insert(tk.END, str(s))
                
            # Entry for new alternative
            entry_frame = tk.Frame(frame)
            entry_frame.pack(fill=tk.X, padx=10, pady=5)
            
            tk.Label(entry_frame, text="Start (HH:MM):").grid(row=0, column=0, padx=2)
            start_var = tk.StringVar()
            tk.Entry(entry_frame, textvariable=start_var, width=8).grid(row=0, column=1, padx=2)
            
            tk.Label(entry_frame, text="End (HH:MM):").grid(row=0, column=2, padx=2)
            end_var = tk.StringVar()
            tk.Entry(entry_frame, textvariable=end_var, width=8).grid(row=0, column=3, padx=2)
            
            tk.Label(entry_frame, text="Room:").grid(row=0, column=4, padx=2)
            room_var = tk.StringVar()
            tk.Entry(entry_frame, textvariable=room_var, width=8).grid(row=0, column=5, padx=2)
            
            def add_alt(c=course, lb=listbox, sv=start_var, ev=end_var, rv=room_var):
                try:
                    s_min = time_to_minutes(sv.get())
                    e_min = time_to_minutes(ev.get())
                    if s_min >= e_min:
                        raise ValueError("Start must be before End")
                    slot = TimeSlot(s_min, e_min, rv.get() or "TBA")
                    c.possible_slots.append(slot)
                    lb.insert(tk.END, str(slot))
                    sv.set("")
                    ev.set("")
                    rv.set("")
                except Exception as e:
                    messagebox.showerror("Error", str(e))
                    
            ttk.Button(entry_frame, text="Add Option", command=add_alt).grid(row=0, column=6, padx=5)

            # Recommend button using Minimax
            def recommend_alt(c=course):
                current_assignment = {}
                for n, crs in self.courses.items():
                    if n != c.name and crs.possible_slots:
                        current_assignment[n] = crs.possible_slots[0]
                
                rem = [crs for n, crs in self.courses.items() if n != c.name]
                
                best_slot = get_best_alternative(c, rem, current_assignment)
                if best_slot:
                    messagebox.showinfo("Minimax Recommendation", f"Best option for {c.name} is:\n{best_slot}\nThis minimizes future clashes based on heuristic evaluation.")
                else:
                    messagebox.showinfo("Minimax Recommendation", "No alternative slots available to evaluate.")
            
            ttk.Button(frame, text="Recommend Best Option (Minimax)", command=recommend_alt).pack(pady=5)
            
            def remove_course(c_name=c_name):
                if c_name in self.courses:
                    del self.courses[c_name]
                    messagebox.showinfo("Removed", f"{c_name} has been removed from the schedule.")
            
            ttk.Button(frame, text="Remove Course", command=remove_course).pack(pady=5)

        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="Confirm Alternatives", command=self._on_confirm).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="Cancel", command=self._on_cancel).pack(side=tk.LEFT, padx=10)
        
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.grab_set()

    def _on_confirm(self):
        self.result_courses = list(self.courses.values())
        self.cancelled = False
        self.destroy()
        
    def _on_cancel(self):
        self.cancelled = True
        self.destroy()
