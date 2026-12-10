"""Medidas a partir de los landmarks de MediaPipe Face Landmarker (sin dependencias de Qt ni OpenCV)."""
from __future__ import annotations

import math
from typing import Any, Sequence

IPD_CM = 6.3  # distancia media entre pupilas de un adulto


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def analyze(lm: Sequence[Any], w: int, h: int, blend: dict[str, float] | None = None,
            matrix: Any = None) -> dict[str, Any]:
    """Geometría de la cara: pupilas, giro, apertura de ojos y boca, y pose de la cabeza."""
    def p(i: int) -> tuple[float, float]:
        return lm[i].x * w, lm[i].y * h

    def d(i: int, j: int) -> float:
        a, b = p(i), p(j)
        return math.hypot(a[0] - b[0], a[1] - b[1]) or 1e-6

    a, b, nose = p(468), p(473), p(1)
    lc, rc = p(234), p(454)
    half_w = max(1.0, abs(rc[0] - lc[0]) / 2)
    # desplazamiento horizontal de la nariz respecto al centro de la cara: + = giro hacia tu izquierda
    off = (nose[0] - (lc[0] + rc[0]) / 2) / half_w
    ipd = math.hypot(a[0] - b[0], a[1] - b[1]) or 1e-6
    eye_y = (a[1] + b[1]) / 2
    face_h = d(10, 152)
    roll = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    if roll > 90:
        roll -= 180
    elif roll < -90:
        roll += 180
    ear = (d(159, 145) / d(33, 133) + d(386, 374) / d(263, 362)) / 2

    lid = jaw = None
    if blend and "eyeBlinkLeft" in blend and "eyeBlinkRight" in blend:
        lid = (blend["eyeBlinkLeft"] + blend["eyeBlinkRight"]) / 2
    if blend and "jawOpen" in blend:
        jaw = blend["jawOpen"]
    if jaw is None:
        jaw = min(1.0, d(13, 14) / d(61, 291) / 0.9)

    pitch_ratio = (nose[1] - eye_y) / face_h
    if matrix is not None:
        pitch = math.degrees(math.atan2(matrix[2][1], matrix[2][2]))
        yaw = math.degrees(math.asin(_clamp(-matrix[2][0], -1, 1)))
    else:
        pitch, yaw = pitch_ratio * 200, 0.0
    return {"ipd": ipd, "ypos": eye_y / h, "pitch_ratio": pitch_ratio, "roll": roll, "off": off,
            "ear": ear, "lid": lid, "jaw": jaw, "pitch": pitch, "yaw": yaw, "has_matrix": matrix is not None}


def head_pose(g: dict[str, Any], base: dict[str, Any]) -> dict[str, float]:
    """Orientación de la cabeza respecto a la posición de referencia y respecto a la cámara.

    La magnitud sale de la matriz de pose de MediaPipe; el sentido, de los landmarks
    (no depende de si el vídeo se muestra en espejo). + = hacia tu izquierda / hacia abajo.
    """
    def sgn(v: float) -> int:
        return -1 if v < 0 else 1

    d_off = g.get("off", 0.0) - base.get("off", 0.0)
    if g.get("has_matrix") and base.get("has_matrix"):
        d_yaw = abs(g["yaw"] - base["yaw"])
        d_pitch = abs(g["pitch"] - base["pitch"])
        cam_yaw, cam_pitch = abs(g["yaw"]), abs(g["pitch"])
    else:
        d_yaw = abs(math.degrees(math.asin(_clamp(d_off / 0.9, -1, 1))))
        d_pitch = abs(g["pitch_ratio"] - base["pitch_ratio"]) * 200
        cam_yaw = abs(math.degrees(math.asin(_clamp(g.get("off", 0.0) / 0.9, -1, 1))))
        cam_pitch = 0.0
    return {"yaw": d_yaw * sgn(d_off), "pitch": d_pitch * sgn(g["pitch_ratio"] - base["pitch_ratio"]),
            "roll": g["roll"] - base.get("roll", 0.0), "cam_yaw": cam_yaw, "cam_pitch": cam_pitch}


def head_info(yaw: float | None, pitch: float | None, roll: float | None,
              head_max: float = 25) -> tuple[str, bool, str, str] | None:
    """Clasifica la orientación: (clave, ¿avisar?, texto corto, explicación)."""
    if yaw is None or pitch is None or roll is None:
        return None
    side = lambda v: "izquierda" if v > 0 else "derecha"  # noqa: E731
    if abs(yaw) >= head_max:
        return ("turn", True, f"Girada a la {side(yaw)}", f"Giras la cabeza {abs(yaw):.0f}° hacia tu {side(yaw)}.")
    if abs(roll) >= 15:
        return ("tilt", True, "Ladeada", f"Inclinas la cabeza {abs(roll):.0f}° hacia tu {side(roll)}.")
    if pitch >= 20:
        return ("down", False, "Mirando abajo", f"Bajas la cabeza {pitch:.0f}°. Normal si miras el teclado.")
    if pitch <= -15:
        return ("up", False, "Mirando arriba", f"Subes la cabeza {-pitch:.0f}°. ¿La pantalla está muy alta?")
    return ("front", False, "De frente",
            f"Giro {abs(yaw):.0f}° · inclinación {abs(pitch):.0f}° · ladeo {abs(roll):.0f}°.")


def distance_cm(ipd_px: float, frame_w: int, cal: dict[str, Any] | None) -> float:
    """Con calibración, regla de tres con la distancia medida; sin ella, óptica típica de webcam."""
    if cal and cal.get("ipd_px"):
        return cal["distance_cm"] * cal["ipd_px"] / ipd_px
    return 0.75 * frame_w * IPD_CM / ipd_px


def posture_score(g: dict[str, Any], base: dict[str, Any]) -> float:
    """100 = como en la posición de referencia; resta por giro, caída, avance e inclinación."""
    pen = (max(0.0, abs(g["roll"]) - 5) * 3
           + max(0.0, g["ypos"] - base["ypos"] - 0.03) * 300
           + max(0.0, g["ipd"] / base["ipd"] - 1.1) * 150
           + max(0.0, abs(g["pitch_ratio"] - base["pitch_ratio"]) - 0.03) * 400)
    return _clamp(100 - pen, 0, 100)
