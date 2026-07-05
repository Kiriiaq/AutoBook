#!/usr/bin/env python3
"""Build AutoBook executable with PyInstaller.

Usage:
    python build.py                # Full onefile, no console (production)
    python build.py --dir          # Full ONEDIR, no console (RECOMMANDE livraison)
    python build.py --light        # Light onefile, no console (production)
    python build.py --debug        # Full build, console kept (debug)
    python build.py --all          # Build BOTH : light onefile no-console + debug

Notes:
    - --dir : distribution ONEDIR (dossier dist/<nom>/ avec l'exe + les DLL a
      cote). CORRECTIF de l'erreur "Failed to load Python DLL ..._MEIxxxx\\
      python311.dll / LoadLibrary" (T-087) : le mode onefile re-extrait les
      DLL natives dans %TEMP% a chaque lancement, ce qui echoue si un
      antivirus, les droits sur %TEMP% ou le mapping memoire l'interdisent.
      Onedir ne fait AUCUNE extraction runtime -> lancement fiable.
      Livrer le dossier entier (zippe), lancer dist/<nom>/<nom>.exe.
    - --light : exclut les libs lourdes, exige Python + deps sur la machine cible
    - --debug : garde la console noire ouverte (utile pour voir les stacktraces)
    - sans flag : onefile "full" complet, sans console
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "AutoBook"
# B-22 audit : version unique lue depuis src/__init__.py
sys.path.insert(0, str(Path(__file__).parent))
from src import __version__ as VERSION  # noqa: E402

ICON = "assets/icons/icon.ico"

HIDDEN_IMPORTS = [
    "customtkinter", "darkdetect",
    "reportlab", "reportlab.lib.colors", "reportlab.lib.pagesizes",
    "reportlab.pdfgen.canvas", "reportlab.platypus",
    "PIL", "rawpy", "imageio", "pillow_heif", "tqdm", "dateutil", "requests",
]

EXCLUDE_MODULES = [
    "scipy", "cv2", "dlib", "moviepy", "whisper", "oletools",
    "pandas", "numpy", "openpyxl", "fitz", "pymupdf",
    "docx", "pptx", "PyPDF2", "matplotlib", "seaborn", "win32com",
]

GLOBAL_EXCLUDES = [
    "unittest", "test", "tests", "pytest", "pydoc", "doctest",
    "lib2to3", "ensurepip", "venv", "distutils",
    "setuptools", "pkg_resources", "pip",
    "tkinter.test", "idlelib",
    "matplotlib.tests", "numpy.tests", "pandas.tests", "scipy.tests",
]

# All heavy libs to strip in --light mode
ALL_HEAVY_LIBS = [
    "numpy", "pandas", "scipy", "cv2", "matplotlib", "seaborn",
    "pymupdf", "fitz", "reportlab", "shapely", "dlib",
    "moviepy", "whisper", "PIL", "Pillow",
    "docx", "pptx", "openpyxl", "xlrd", "xlsxwriter",
    "PyPDF2", "oletools", "win32com", "pythoncom", "pywintypes",
    "customtkinter", "darkdetect", "requests", "pydantic",
    "ollama", "rawpy", "imageio", "pillow_heif",
    "tqdm", "exifread", "piexif", "tinydb", "edge_tts",
    "flask", "aiohttp", "openai", "gtts", "praw", "bs4",
    "CTkMessagebox", "CTkToolTip", "easygui",
    "chardet", "unidecode", "send2trash", "yaml",
    "tomli", "tomli_w", "pdfplumber",
]


def _output_suffix(light: bool, debug: bool) -> str:
    """Suffixe applique au nom de sortie pour distinguer les variantes."""
    parts = []
    if light:
        parts.append("light")
    if debug:
        parts.append("debug")
    return ("-" + "-".join(parts)) if parts else ""


def build(light: bool = False, debug: bool = False,
          onedir: bool = False) -> Path:
    """Construit un executable PyInstaller.

    Args:
        light: si True, exclut les libs lourdes (necessite Python sur la cible)
        debug: si True, garde la fenetre console (utile pour stack-traces live)
        onedir: si True, distribution ONEDIR (dossier) au lieu de onefile —
            corrige l'erreur de chargement de python311.dll (T-087).

    Returns:
        Le chemin de l'executable produit.
    """
    project_dir = Path(__file__).parent
    suffix = _output_suffix(light=light, debug=debug)
    output_name = f"{APP_NAME}-{VERSION}{suffix}"
    dist_dir = project_dir / "dist"
    build_dir = project_dir / "build"

    # Clean build artifacts (specifiques a cette variante)
    variant_build = build_dir / output_name
    if variant_build.exists():
        shutil.rmtree(variant_build)
    # On nettoie aussi les .spec generes precedemment pour CETTE variante.
    spec_file = project_dir / f"{output_name}.spec"
    if spec_file.exists():
        spec_file.unlink()
    dist_dir.mkdir(exist_ok=True)

    # `--console` vs `--windowed` :
    # - debug : console noire visible (stdout/stderr visibles)
    # - prod  : --windowed = pas de console. main.py initialise deja
    #           sys.stdout/sys.stderr a un StringIO si ils sont None.
    console_flag = "--console" if debug else "--windowed"

    # onedir (--onedir) evite la re-extraction runtime des DLL natives dans
    # %TEMP% (cause de l'echec LoadLibrary python311.dll) ; onefile reste
    # le defaut pour un livrable en un seul fichier.
    package_flag = "--onedir" if onedir else "--onefile"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        package_flag, console_flag,
        "--name", output_name,
        "--distpath", str(dist_dir),
        "--workpath", str(variant_build),
        "--specpath", str(project_dir),
        "--noconfirm",
    ]

    icon_path = project_dir / ICON
    if icon_path.exists():
        cmd.extend(["--icon", str(icon_path)])

    if light:
        # Light : exclut les libs lourdes mais GARDE les modules necessaires
        keep = set(HIDDEN_IMPORTS)
        for mod in ALL_HEAVY_LIBS:
            if mod not in keep:
                cmd.extend(["--exclude-module", mod])
        for hi in HIDDEN_IMPORTS:
            cmd.extend(["--hidden-import", hi])
        for mod in GLOBAL_EXCLUDES:
            cmd.extend(["--exclude-module", mod])
    else:
        # Full : embarque tout ce qu'il faut, exclut le superflu
        for hi in HIDDEN_IMPORTS:
            cmd.extend(["--hidden-import", hi])
        for mod in EXCLUDE_MODULES + GLOBAL_EXCLUDES:
            cmd.extend(["--exclude-module", mod])

    # Bundle assets + src
    for data_dir in ["assets", "src"]:
        src_path = project_dir / data_dir
        if src_path.exists():
            cmd.extend(["--add-data", f"{src_path}{os.pathsep}{data_dir}"])

    cmd.append(str(project_dir / "main.py"))

    mode_bits = []
    mode_bits.append("light (no libs)" if light else "full")
    mode_bits.append("debug-console" if debug else "no-console")
    mode_label = ", ".join(mode_bits)

    print(f"[build.py] Building {output_name}.exe ({mode_label})...")
    result = subprocess.run(cmd, cwd=str(project_dir))

    # Cleanup intermediaires
    if variant_build.exists():
        shutil.rmtree(variant_build)
    if spec_file.exists():
        spec_file.unlink()

    # onedir : l'exe est dans dist/<output_name>/<output_name>.exe
    # onefile : l'exe est directement dist/<output_name>.exe
    exe = (dist_dir / output_name / f"{output_name}.exe" if onedir
           else dist_dir / f"{output_name}.exe")
    if result.returncode == 0 and exe.exists():
        if onedir:
            folder = dist_dir / output_name
            size = sum(f.stat().st_size for f in folder.rglob("*")) / (1024 * 1024)
            print(f"[build.py] OK  : {folder.name}/ (dossier, {size:.1f} MB) "
                  f"-> lancer {exe.relative_to(dist_dir)}")
        else:
            size = exe.stat().st_size / (1024 * 1024)
            print(f"[build.py] OK  : {exe.name} ({size:.1f} MB)")
        return exe
    else:
        print(f"[build.py] FAIL: {output_name} did not build")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=f"Build {APP_NAME}")
    parser.add_argument(
        "--dir", dest="onedir", action="store_true",
        help="Distribution ONEDIR (dossier) — corrige l'echec de chargement "
             "de python311.dll au lancement (recommande pour la livraison).",
    )
    parser.add_argument(
        "--light", action="store_true",
        help="Light onefile sans libs lourdes (Python + deps requis sur cible)",
    )
    parser.add_argument(
        "--debug", action="store_true",
        help="Conserve la console noire pour debug (stack-traces visibles)",
    )
    parser.add_argument(
        "--all", action="store_true",
        help="Construit DEUX variantes : light no-console + full debug-console",
    )
    args = parser.parse_args()

    if args.all:
        # Variante 1 : light onefile sans console (livraison legere)
        exe_light = build(light=True, debug=False)
        # Variante 2 : full avec console (debug)
        exe_debug = build(light=False, debug=True)
        print("\n[build.py] All variants built:")
        print(f"  - {exe_light}")
        print(f"  - {exe_debug}")
    else:
        build(light=args.light, debug=args.debug, onedir=args.onedir)
