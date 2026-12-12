"""Fuentes simuladas (para demostración y para el modo ESP32 sin hardware)."""
from __future__ import annotations

import random

from .model import FatigueReading, Reading
from .mood import MoodReading, scores as mood_scores


class SimSource:
    """Valores controlados desde la interfaz, con un poco de ruido."""

    def __init__(self, esp: bool = False, rng: random.Random | None = None):
        self.esp = esp
        self.rng = rng or random.Random()
        self.d, self.l, self.p = 64.0, 58.0, 86.0
        self.yaw, self.roll = 0.0, 0.0
        self.normal()

    # gesto simulado para cada ánimo (rasgos ya restada la cara en reposo)
    FACES = {
        "calm": {},
        "happy": {"smile": 0.4},
        "focus": {"bdown": 0.15},
        "tense": {"bdown": 0.3, "press": 0.25},
        "low": {"frown": 0.22, "binner": 0.15},
        "surprise": {"wide": 0.3, "binner": 0.2, "bouter": 0.2},
    }

    def normal(self) -> None:
        self.away = False
        self.drowsy = False
        self.sleep_since: float | None = None
        self.yawns: list[float] = []
        self.nods: list[float] = []
        self.mood = "calm"

    def _j(self, v: float, a: float) -> float:
        return v + (self.rng.random() - 0.5) * a

    def read(self, now: float) -> Reading:
        flags = {"sensors": ["HC-SR04", "LDR", "flex"], "simulated": True} if self.esp else {"simulated": True}
        self.yawns = [x for x in self.yawns if x > now - 300]
        self.nods = [x for x in self.nods if x > now - 300]
        light = round(self._j(self.l, 4))
        if self.away:
            return Reading(None, light, None, False, None, {**flags, "faceDetected": False})
        fat = None
        if not self.esp:
            dz = self.drowsy
            closed = now - self.sleep_since if self.sleep_since is not None else 0.0
            fat = FatigueReading(
                closed_for=closed,
                perclos=min(100.0, 40 + closed * 5) if self.sleep_since is not None
                else max(0.0, self._j(20 if dz else 4, 3)),
                blink_rate=round(self._j(9 if dz else 15, 3)),
                blink_ms=self._j(390 if dz else 170, 30),
                long_blinks=self._j(5, 1.5) if dz else max(0.0, self._j(0.3, 0.4)),
                micro=2 if dz else 0,
                yawns=len(self.yawns),
                nods=len(self.nods),
            )
        post = max(0.0, min(100.0, self._j(self.p, 5)))
        head = None
        if not self.esp:
            nod = any(x > now - 2.5 for x in self.nods)
            yaw, pitch = self._j(self.yaw, 2.5), self._j(24 if nod else (100 - self.p) / 4, 2)
            head = {"yaw": yaw, "pitch": pitch, "roll": self._j(self.roll, 1.5),
                    "cam_yaw": abs(yaw + 3), "cam_pitch": abs(pitch + 8)}
        mood = None
        if not self.esp:
            face = self.FACES.get(self.mood, {})
            d = {k: max(0.0, self._j(face.get(k, 0.02), 0.04))
                 for k in ("smile", "frown", "bdown", "binner", "bouter", "press", "sneer", "wide")}
            mood = MoodReading(scores=mood_scores(d))
        return Reading(self._j(self.d, 2.4), light, post, True, fat, flags, head, mood)
