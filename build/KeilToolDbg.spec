# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 鎵撳寘閰嶇疆锛氬崟鏂囦欢 exe锛宎ssets/ 鏀惧湪 exe 鏃佽竟锛堜笉濉炶繘 exe锛夈€?
MDK524a.EXE 鏈?780 MB锛屽杩?onefile 浼氳姣忔鍚姩閮借В鍘嬩竴閬嶏紱鎵€浠?exe 鍙甫
Python 杩愯鏃?+ 鍥炬爣锛屽畨瑁呭寘涓庨┍鍔ㄤ粛浠?exe 鍚岀骇鐨?assets/ 璇诲彇銆?"""
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent if 'SPECPATH' in globals() else Path.cwd()
SRC = ROOT / "src"


a = Analysis(
    [str(SRC / "app.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[(str(SRC / "data" / "icons.svg"), "data")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter", "unittest", "pydoc", "doctest", "test", "distutils",
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
        "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtQuick",
        "PySide6.QtQml", "PySide6.QtCharts", "PySide6.QtDataVisualization",
        "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtPositioning",
        "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtSql",
        "PySide6.QtTest", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
        "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtOpenGL",
    ],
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
    name='KeilToolDbg',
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
    icon=str(ROOT / "assets" / "app.ico"),
)

