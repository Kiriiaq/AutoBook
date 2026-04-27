#!/usr/bin/env python3
"""
AutoBook v1.0.0 - Professional Album Maker
Main entry point for the application.
"""

import sys
import os
import io
from pathlib import Path

# PyInstaller stdout/stderr fix
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

# Path setup
if getattr(sys, 'frozen', False):
    base_path = Path(sys._MEIPASS)
else:
    base_path = Path(__file__).parent

src_path = base_path / 'src'
if src_path.exists():
    sys.path.insert(0, str(src_path))
sys.path.insert(0, str(base_path))

# Hi-DPI awareness (Windows)
if sys.platform == "win32":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

# Taskbar icon fix (Windows)
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AutoBook.v1.0")
    except Exception:
        pass


def main():
    """Main entry point with splash screen."""
    import time
    from src.utils.splash_screen import SplashScreen

    debug = os.environ.get("AUTOBOOK_DEBUG", "0") == "1"
    if debug:
        import logging
        logging.basicConfig(level=logging.DEBUG)

    # Splash screen with progress (all in main thread)
    splash = SplashScreen("AutoBook", "1.0.0", width=450, height=220)
    splash.show()

    try:
        splash.update_progress(20, "Loading configuration...")
        time.sleep(0.1)

        splash.update_progress(40, "Initializing modules...")
        time.sleep(0.1)

        splash.update_progress(60, "Creating interface...")
        from src.ui.main_window import AlbumMakerGUI
        app = AlbumMakerGUI()
        time.sleep(0.1)

        splash.update_progress(80, "Finalizing...")
        time.sleep(0.1)

        splash.update_progress(100, "Starting...")
        time.sleep(0.2)

        splash.close()
        app.mainloop()

    except Exception as e:
        splash.close()
        import traceback
        traceback.print_exc()
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Error", f"Failed to start: {e}")
            root.destroy()
        except:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
