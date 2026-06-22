import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.course import Course
from models.time_slot import TimeSlot
from optimization.optimizer import optimize_schedule
from utils.time_utils import time_to_minutes, minutes_to_time

def test_optimization():
    print("Setting up courses...")
    math = Course("Math", [TimeSlot(time_to_minutes("09:00"), time_to_minutes("10:00"), "101")])
    
    physics = Course("Physics", [
        TimeSlot(time_to_minutes("09:30"), time_to_minutes("10:30"), "102"), # Clashing
        TimeSlot(time_to_minutes("10:30"), time_to_minutes("11:30"), "102")  # Alternative
    ])
    
    chemistry = Course("Chemistry", [
        TimeSlot(time_to_minutes("11:00"), time_to_minutes("12:00"), "103"), # Clashing with Alternative
        TimeSlot(time_to_minutes("12:00"), time_to_minutes("13:00"), "103")  # Clear Alternative
    ])

    courses = [math, physics, chemistry]
    print("Running optimize_schedule...")
    
    best = optimize_schedule(courses)
    
    if best:
        print("Success! Optimal assignment found:")
        for c, s in best.items():
            print(f"  {c}: {minutes_to_time(s.start)}-{minutes_to_time(s.end)} ({s.room})")
    else:
        print("Failed to find a clash-free schedule.")

if __name__ == "__main__":
    test_optimization()
