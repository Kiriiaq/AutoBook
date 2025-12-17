# -*- mode: python ; coding: utf-8 -*-
"""
AutoBook - Spec file for PyInstaller (Version Debug)
Générateur d'albums photo PDF à partir de données Polarsteps
Version avec console pour le débogage
"""

import sys
import os

block_cipher = None

# Chemin de base
base_path = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    ['gui.py'],
    pathex=[base_path],
    binaries=[],
    datas=[
        ('ico', 'ico'),  # Include icons for window
    ],
    hiddenimports=[
        'PIL',
        'PIL.Image',
        'reportlab',
        'reportlab.lib.pagesizes',
        'reportlab.pdfbase',
        'reportlab.pdfbase.ttfonts',
        'reportlab.pdfgen.canvas',
        'tqdm',
        'customtkinter',
        'src.core.models',
        'src.core.pdf_generator',
        'src.core.font_manager',
        'src.config.settings',
        'src.config.themes',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclure les bibliothèques ML/AI non utilisées
        'tensorflow', 'tensorflow_core', 'tensorflow_estimator', 'tensorboard',
        'torch', 'torchvision', 'keras', 'scipy', 'pandas', 'matplotlib',
        'IPython', 'jupyter', 'notebook', 'cv2', 'opencv', 'h5py', 'grpc', 'google',
        'PyQt5', 'PyQt6', 'PySide2', 'PySide6',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='AutoBook_Debug',
    debug=True,  # Mode debug activé
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # Pas de compression pour debug
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Console visible pour voir les erreurs
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='ico/icon full.ico',
)
