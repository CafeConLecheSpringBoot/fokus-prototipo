"""Detección de cansancio a partir de párpados, boca y pose de la cabeza.

1. Línea base personal: los primeros segundos mirando la pantalla con normalidad.
2. El cierre del ojo se mide respecto a esa base (gafas u ojos rasgados no cuentan como cerrados).
3. Se descartan los fotogramas con la cabeza girada o mirando al teclado: ahí los párpados engañan.
4. Señales: PERCLOS ponderado en el tiempo, parpadeos lentos, duración media del parpadeo,
   microsueños, bostezos, cabezadas (los ojos se cierran y luego cae la cabeza) y tiempo seguido.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from .model import FatigueReading

CAL_S = 30.0
WINDOW_S = 60.0
LONG_WINDOW_S = 300.0


def clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


@dataclass
class EyeSample:
    lid: float | None   # media de eyeBlinkLeft/Right (0 abierto, 1 cerrado) o None sin blendshapes
    ear: float          # eye aspect ratio de los landmarks
    jaw: float          # apertura de la boca 0..1
    pitch: float        # grados
    yaw: float          # grados


class FatigueTracker:
    def __init__(self, cal_s: float = CAL_S):
        self.cal_s = cal_s
        self.reset()

    def reset(self) -> None:
        self.t0: float | None = None
        self.cal: list[EyeSample] = []
        self.base: dict[str, float | None] | None = None
        self.hist: list[tuple[float, float, bool, bool]] = []   # (t, dt, válido, ojos ≥75 % cerrados)
        self.blinks: list[tuple[float, float]] = []              # (t, duración)
        self.yawns: list[float] = []
        self.nods: list[float] = []
        self.micro: list[float] = []
        self.closed_since: float | None = None
        self.jaw_since: float | None = None
        self.jaw_counted = False
        self.last: float | None = None
        self.nod_start: float | None = None

    def lost_face(self) -> None:
        self.closed_since = None
        self.jaw_since = None
        self.last = None
        self.nod_start = None

    def closure(self, s: EyeSample) -> float:
        b = self.base
        assert b is not None
        if b["lid"] is not None and s.lid is not None:
            return clamp01((s.lid - b["lid"]) / max(0.2, 1 - b["lid"]))
        return clamp01((b["ear"] - s.ear) / (b["ear"] * 0.8))

    def feed(self, s: EyeSample, t: float) -> None:
        dt = min(0.25, t - self.last) if self.last is not None else 0.125
        self.last = t
        if self.base is None:
            if self.t0 is None:
                self.t0 = t
            self.cal.append(s)
            if t - self.t0 >= self.cal_s and len(self.cal) >= 20:
                c = self.cal
                self.base = {
                    "lid": None if c[0].lid is None else median(x.lid for x in c if x.lid is not None),
                    "ear": median(x.ear for x in c),
                    "pitch": median(x.pitch for x in c),
                    "yaw": median(x.yaw for x in c),
                }
                self.cal = []
            return

        dp = abs(s.pitch - self.base["pitch"])
        dy = abs(s.yaw - self.base["yaw"])
        valid = dp < 15 and dy < 25
        clo = self.closure(s)

        self.hist.append((t, dt, valid, valid and clo >= 0.75))
        while self.hist and self.hist[0][0] < t - WINDOW_S:
            self.hist.pop(0)

        # parpadeo / microsueño: el cierre solo puede empezar mirando a la pantalla
        if clo >= 0.55 and (valid or self.closed_since is not None):
            if self.closed_since is None:
                self.closed_since = t
        elif self.closed_since is not None:
            d = t - self.closed_since
            if 0.06 <= d <= 4:
                self.blinks.append((t, d))
            if 0.5 <= d <= 4:
                self.micro.append(t)
            self.closed_since = None

        # bostezo: boca muy abierta 1,5 s o más
        if s.jaw > 0.55:
            if self.jaw_since is None:
                self.jaw_since, self.jaw_counted = t, False
            if not self.jaw_counted and t - self.jaw_since >= 1.5:
                self.yawns.append(t)
                self.jaw_counted = True
        else:
            self.jaw_since = None

        # cabezada: ojos ya cerrados ≥0,3 s, la cabeza cae >12° y vuelve en ≤4 s
        if self.nod_start is None:
            if dp > 12 and self.closed_since is not None and t - self.closed_since >= 0.3:
                self.nod_start = t
        elif dp < 6:
            if t - self.nod_start <= 4:
                self.nods.append(t)
            self.nod_start = None
        elif t - self.nod_start > 4:
            self.nod_start = None

        self.blinks = [b for b in self.blinks if b[0] > t - WINDOW_S]
        self.yawns = [x for x in self.yawns if x > t - LONG_WINDOW_S]
        self.nods = [x for x in self.nods if x > t - LONG_WINDOW_S]
        self.micro = [x for x in self.micro if x > t - LONG_WINDOW_S]

    def reading(self, t: float) -> FatigueReading:
        if self.base is None:
            left = self.cal_s - (0 if self.t0 is None else t - self.t0)
            return FatigueReading(calib_left=max(1, int(left + 0.999)))
        tv = tc = ta = 0.0
        for _, dt, valid, closed in self.hist:
            ta += dt
            if valid:
                tv += dt
                if closed:
                    tc += dt
        span = min(WINDOW_S, max(10.0, t - self.hist[0][0])) if self.hist else WINDOW_S
        b = self.blinks
        return FatigueReading(
            calib_left=0,
            closed_for=0.0 if self.closed_since is None else t - self.closed_since,
            perclos=tc / tv * 100 if tv > 3 else 0.0,
            blink_rate=len(b) * 60 / span,
            blink_ms=sum(min(d, 1.5) for _, d in b) / len(b) * 1000 if b else 0.0,
            long_blinks=sum(1 for _, d in b if d >= 0.3) * 60 / span,
            micro=len([x for x in self.micro if x > t - LONG_WINDOW_S]),
            yawns=len([x for x in self.yawns if x > t - LONG_WINDOW_S]),
            nods=len([x for x in self.nods if x > t - LONG_WINDOW_S]),
            valid=tv / ta if ta else 1.0,
        )


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def fatigue_score(f: FatigueReading, on_task_min: float) -> tuple[float, list[str]]:
    """Puntuación 0-100 y los dos motivos que más pesan."""
    parts = [
        (f"PERCLOS {round(f.perclos)} %", 30 * clamp01((f.perclos - 4) / 21)),
        ("parpadeos lentos", 20 * clamp01(f.long_blinks / 6)),
        (f"parpadeo de {round(f.blink_ms)} ms", 10 * clamp01((f.blink_ms - 180) / 240)),
        (_plural(f.yawns, "bostezo", "bostezos"), 15 * clamp01(f.yawns / 3)),
        (_plural(f.micro, "microsueño", "microsueños"), 10 * clamp01(f.micro / 2)),
        (_plural(f.nods, "cabezada", "cabezadas"), 10 * clamp01(f.nods)),
        (f"{round(on_task_min)} min sin parar", 5 * clamp01((on_task_min - 60) / 60)),
    ]
    score = sum(w for _, w in parts)
    why = [name for name, w in sorted(parts, key=lambda p: -p[1]) if w >= 3][:2]
    return score, why


def fatigue_level(score: float) -> str:
    if score < 30:
        return "Atento"
    if score < 50:
        return "Algo cansado"
    if score < 70:
        return "Cansado"
    return "Muy cansado"
