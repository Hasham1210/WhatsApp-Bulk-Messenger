"""
╔══════════════════════════════════════════════════════════╗
║          WhatsApp Bulk Messenger Pro  v1.0               ║
║          Entry Point — main.py                           ║
╚══════════════════════════════════════════════════════════╝
Run this file directly in VS Code or compile with PyInstaller.
"""

import sys
import os

# ── Path Setup (works in both development and compiled .exe) ──────────────────
if getattr(sys, 'frozen', False):
    # Running as a PyInstaller-compiled .exe
    ROOT_DIR = os.path.dirname(sys.executable)
    sys.path.insert(0, sys._MEIPASS)   # PyInstaller's temp extraction dir
else:
    # Running in development (e.g., VS Code)
    ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, ROOT_DIR)

# ── Imports ───────────────────────────────────────────────────────────────────
import customtkinter as ctk
from ui.main_window import MainWindow


# ── Entry Point ───────────────────────────────────────────────────────────────
def main() -> None:
    """Configure CustomTkinter and launch the application."""
    ctk.set_appearance_mode("Light")       # Options: "Dark" | "Light" | "System"
    ctk.set_default_color_theme("dark-blue")   # Options: "blue" | "dark-blue" | "green"

    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
