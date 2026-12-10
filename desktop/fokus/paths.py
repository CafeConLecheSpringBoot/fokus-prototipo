"""Rutas de recursos (también dentro del ejecutable de PyInstaller) y de datos del usuario."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def resource(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


def model_path() -> Path:
    return resource("fokus/assets/face_landmarker.task")


def data_dir() -> Path:
    if sys.platform == "darwin":
        d = Path.home() / "Library" / "Application Support" / "Fokus"
    elif sys.platform == "win32":
        d = Path(os.environ.get("APPDATA", Path.home())) / "Fokus"
    else:
        d = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "fokus"
    d.mkdir(parents=True, exist_ok=True)
    return d
