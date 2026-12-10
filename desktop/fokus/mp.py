"""Carga de MediaPipe.

MediaPipe importa matplotlib solo para una función de dibujo 3D que Fokus no usa. Dentro del ejecutable
matplotlib no se incluye (pesa y falla al buscar fuentes), así que se registra un módulo vacío en su lugar.
"""
from __future__ import annotations

import sys
import types


def load():
    if getattr(sys, "frozen", False) and "matplotlib" not in sys.modules:
        mpl = types.ModuleType("matplotlib")
        mpl.pyplot = types.ModuleType("matplotlib.pyplot")
        sys.modules["matplotlib"] = mpl
        sys.modules["matplotlib.pyplot"] = mpl.pyplot
    import mediapipe
    from mediapipe.tasks.python import BaseOptions, vision

    return mediapipe, BaseOptions, vision
