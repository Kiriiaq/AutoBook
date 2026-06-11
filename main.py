#!/usr/bin/env python3
"""
AutoBook - Professional Album Maker
Main entry point for the application.
"""

import io
import os
import sys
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
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AutoBook.v2.3")
    except Exception:
        pass


def main():
    """Main entry point with splash screen.

    Note importante : le splash utilise son propre `tk.Tk()` comme root.
    Si on cree `AlbumMakerGUI` (qui est aussi un Tk root via `ctk.CTk`)
    AVANT que le splash soit detruit, les images Tk de la fenetre principale
    sont liees au root du splash. Quand `splash.close()` detruit ce root,
    on obtient l'erreur "_tkinter.TclError: image 'pyimage1' doesn't exist"
    au lancement du mainloop.

    Ordre correct :
      1. Splash ON
      2. Import des modules (pas d'instanciation Tk)
      3. Splash OFF + petit reset Tk
      4. Creation de `AlbumMakerGUI` (nouveau root propre)
      5. mainloop
    """
    import time
    import tkinter as tk

    from src.utils.splash_screen import SplashScreen

    debug = os.environ.get("AUTOBOOK_DEBUG", "0") == "1"
    if debug:
        import logging
        logging.basicConfig(level=logging.DEBUG)

    from src import __version__
    splash = SplashScreen("AutoBook", __version__, width=450, height=220)
    splash.show()

    try:
        splash.update_progress(20, "Loading configuration...")
        time.sleep(0.1)

        splash.update_progress(50, "Initializing modules...")
        # Import seul : ne cree pas de widget Tk.
        from src.ui.main_window import AlbumMakerGUI
        time.sleep(0.1)

        splash.update_progress(85, "Preparing interface...")
        time.sleep(0.15)

        splash.update_progress(100, "Starting...")
        time.sleep(0.1)

        # Detruire le splash AVANT de construire l'IHM principale,
        # sinon les images de la GUI seront orphelines (pyimage1).
        splash.close()
        # Reset du root Tk par defaut pour eviter une reference morte.
        tk._default_root = None

        app = AlbumMakerGUI()
        app.mainloop()

    except Exception as e:
        splash.close()
        import traceback
        traceback.print_exc()
        try:
            from tkinter import messagebox
            tk._default_root = None
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Error", f"Failed to start: {e}")
            root.destroy()
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
