# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = []
binaries = []
hiddenimports = ["win32timezone"]

# Python 3.15 free-threaded/abi3t compatibility DLL, when present.
python3t_dll = os.path.join(sys.base_prefix, "abi3t-compat", "python3t.dll")
if os.path.isfile(python3t_dll):
    binaries.append((python3t_dll, "."))
    print("Bundling Python 3.15 DLL:", python3t_dll)

for module in ("ui", "core", "google.auth", "google.oauth2", "google.auth.crypt"):
    hiddenimports += collect_submodules(module)

for package in ("PyQt5", "gspread", "cryptography"):
    package_datas, package_binaries, package_hiddenimports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Chiv2AdminDashboard",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=["icon.ico"],
    version='build/versionfile.txt',
)
