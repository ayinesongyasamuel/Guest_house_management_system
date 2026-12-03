"""
Path helper so the database, uploads, and FIRST_LOGIN.txt always live in a
real, persistent folder next to the program - never inside PyInstaller's
temporary extraction folder, which is deleted every time the .exe closes.
"""
import os
import sys


def get_persistent_dir():
    if getattr(sys, "frozen", False):
        # Running as a packaged .exe: use the folder the .exe itself sits in.
        return os.path.dirname(sys.executable)
    # Running from source (python run.py / python desktop_app.py):
    # this file is at <project_root>/app/paths.py
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
