# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for Lead Address Verification System.

Build with:
    pyinstaller build.spec

This bundles launcher.py (which starts Streamlit + opens the browser)
together with app.py, the src/ package, and all Streamlit runtime
data files (metadata, static assets, config schema) that Streamlit
needs to find at runtime but that PyInstaller's static analysis
cannot discover on its own.
"""

import streamlit
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

streamlit_dir = Path(streamlit.__file__).parent

datas = [
    (str(streamlit_dir), "streamlit"),
    ("app.py", "."),
    ("src", "src"),
]
datas += collect_data_files("streamlit")

hiddenimports = []
hiddenimports += collect_submodules("streamlit")
hiddenimports += collect_submodules("altair")
hiddenimports += [
    "fuzzywuzzy",
    "Levenshtein",
    "aiohttp",
    "pandas",
    "requests",
    "validators",
    "watchdog",
]

a = Analysis(
    ["launcher.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="LeadVerifier",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
