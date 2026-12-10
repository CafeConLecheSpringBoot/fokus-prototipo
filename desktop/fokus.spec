# -*- mode: python ; coding: utf-8 -*-
# Empaquetado con PyInstaller:  uv run pyinstaller fokus.spec --noconfirm
# macOS → dist/Fokus.app   ·   Windows → dist/Fokus.exe   ·   Linux → dist/Fokus
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

VERSION = "0.1.0"

datas = [("fokus/assets/face_landmarker.task", "fokus/assets")] + collect_data_files("mediapipe")
binaries = collect_dynamic_libs("mediapipe")
excludes = ["tkinter", "matplotlib", "IPython", "pytest",
            "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore", "PySide6.QtQuick"]

a = Analysis(["run_fokus.py"], pathex=["."], binaries=binaries, datas=datas, excludes=excludes)
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Fokus", console=False)
    coll = COLLECT(exe, a.binaries, a.datas, name="Fokus")
    app = BUNDLE(
        coll, name="Fokus.app", bundle_identifier="es.fokus.desktop",
        info_plist={
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            "NSCameraUsageDescription": "Fokus usa la cámara para medir distancia, postura, presencia y cansancio. "
                                        "El vídeo se procesa en este equipo y no se guarda ni se envía.",
        },
    )
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="Fokus", console=False, upx=False)
