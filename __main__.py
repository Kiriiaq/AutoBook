"""Point d'entrée principal du package Album Maker."""

import sys


def main():
    """Lance l'interface appropriée selon les arguments."""
    if len(sys.argv) > 1 and sys.argv[1] == 'gui':
        from album_maker.gui import run_gui
        run_gui()
    else:
        from album_maker.cli import main as cli_main
        cli_main()


if __name__ == '__main__':
    main()
