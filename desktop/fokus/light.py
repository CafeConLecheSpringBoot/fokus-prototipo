"""Luz estimada a partir de la imagen de la webcam.

La cámara ajusta sola la exposición, así que el brillo medio de la imagen no mide la luz de la
habitación: con buena luz se queda en torno a 40-50 de 100. Solo baja de ahí cuando la cámara ya no
puede compensar (habitación oscura). Por eso el nivel se reescala para que ese punto cuente como
luz buena, se mira también el brillo de la cara y se detecta el contraluz (cara mucho más oscura
que el fondo)."""
from __future__ import annotations

DARK, GOOD = 8.0, 38.0     # brillo (0-100) que cuenta como nivel 0 y como nivel 100
BACKLIT_RATIO = 0.6        # cara por debajo del 60 % del brillo de la imagen = contraluz
BACKLIT_MIN_BG = 30.0      # solo hay contraluz si el fondo está claro
BACKLIT_CAP = 30           # con contraluz el nivel no pasa de aquí, para que avise


def level(bright: float) -> int:
    return round(max(0.0, min(1.0, (bright - DARK) / (GOOD - DARK))) * 100)


def estimate(frame_mean: float, face_mean: float | None = None) -> tuple[int, bool]:
    """frame_mean y face_mean en 0-100 (luminancia). Devuelve (nivel 0-100, contraluz)."""
    if face_mean is None:
        return level(frame_mean), False
    backlit = frame_mean >= BACKLIT_MIN_BG and face_mean < BACKLIT_RATIO * frame_mean
    lv = level((frame_mean + face_mean) / 2)
    return (min(lv, BACKLIT_CAP) if backlit else lv), backlit
