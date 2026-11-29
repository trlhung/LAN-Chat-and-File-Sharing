# -*- mode: python ; coding: utf-8 -*-
"""
LANChat.spec - Cấu hình đóng gói PyInstaller chế độ --onedir --windowed.
Hỗ trợ mở cực nhanh và khởi chạy đồng thời nhiều instance trên cùng 1 Desktop.
"""

import os

project_root = os.path.abspath(SPECPATH)
icon_file = os.path.join(project_root, "assets", "app_icon.ico")
datas = []
if os.path.isfile(icon_file):
    datas.append((icon_file, "assets"))

a = Analysis(
    ["app.py"],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "PyQt6.QtSvg",
        "PyQt6.QtMultimedia",
        "PyQt6.QtMultimediaWidgets",
        "PyQt6.QtNetwork",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "unittest",
        "pydoc",
        "PyQt6.QtQuick",
        "PyQt6.QtQuickWidgets",
        "PyQt6.QtQml",
        "PyQt6.QtBluetooth",
        "PyQt6.QtNfc",
        "PyQt6.QtSensors",
        "PyQt6.QtSerialPort",
        "PyQt6.QtPositioning",
        "PyQt6.QtRemoteObjects",
        "PyQt6.QtWebSockets",
        "PyQt6.QtWebChannel",
        "PyQt6.QtPdf",
        "PyQt6.QtDesigner",
        "PyQt6.QtHelp",
        "PyQt6.QtSql",
        "PyQt6.QtTest",
        "PyQt6.QtXml",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LANChat",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=icon_file if os.path.isfile(icon_file) else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="LANChat",
)
