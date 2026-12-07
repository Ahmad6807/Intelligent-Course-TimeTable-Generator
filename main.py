"""Entry point for the Intelligent Course Timetable Generator."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

TKINTER_MISSING_MESSAGE = """\
Tkinter is not available for this Python installation.
The application needs Tkinter, the standard Python GUI toolkit.

Install it, then run "python main.py" again:

  Debian/Ubuntu:  sudo apt install python3-tk
  Fedora/RHEL:    sudo dnf install python3-tkinter
  Arch:           sudo pacman -S tk
  macOS:          brew install python-tk
                  (or re-run the python.org installer, which includes Tk)
  Windows:        re-run the official Python installer and enable
                  "tcl/tk and IDLE"

Note: on some Linux distributions the package is named python3-tkinter.
"""

DISPLAY_MISSING_MESSAGE = """\
Could not open the timetable window: {error}

Tkinter needs a graphical display. If you are connected over SSH or inside a
container, forward your display ("ssh -X") or run the application on a desktop
session. On a headless machine, the test suite still runs:

  python -m pytest test_algorithms.py -q
"""


def main() -> int:
    """Start the GUI. Returns a process exit code instead of raising."""
    try:
        import tkinter  # noqa: F401  (probe before importing the GUI package)
    except ImportError:
        print(TKINTER_MISSING_MESSAGE, file=sys.stderr)
        return 1

    from gui.main_window import MainWindow

    try:
        app = MainWindow()
    except tkinter.TclError as exc:
        print(DISPLAY_MISSING_MESSAGE.format(error=exc), file=sys.stderr)
        return 1

    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
