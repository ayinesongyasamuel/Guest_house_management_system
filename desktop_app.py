"""
Desktop launcher for the Guesthouse Management System.

Running this (or the .exe built from it) starts the app's server in the
background and opens it in its own window, like a normal Windows program -
no browser tab, no typing in a web address.

For development:   python desktop_app.py
Packaged into an .exe with the included guesthouse_app.spec file - see
README.md section 7 for the exact command.
"""
import os
import sys
import threading
import time
import socket

# Make sure 'app' is importable whether this runs from source or frozen.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

import webview
from app import create_app

HOST = "127.0.0.1"
PORT = 5000


def port_is_open(host, port, timeout=0.3):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def start_server():
    app = create_app()
    # use_reloader=False is required: the reloader spawns a second process,
    # which breaks both PyInstaller bundles and the webview window below.
    app.run(host=HOST, port=PORT, debug=False, use_reloader=False)


def main():
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Wait for the server to actually be ready before opening the window,
    # instead of a fixed sleep that could be too short on a slow machine.
    for _ in range(100):  # up to ~10 seconds
        if port_is_open(HOST, PORT):
            break
        time.sleep(0.1)

    webview.create_window(
        "Guesthouse Management System",
        f"http://{HOST}:{PORT}",
        width=1300,
        height=850,
        min_size=(1000, 650),
    )
    webview.start()


if __name__ == "__main__":
    main()
