"""Estado de ánimo aproximado a partir de la expresión de la cara (blendshapes de MediaPipe).

No es un diagnóstico: lee gestos (sonrisa, ceño, labios apretados, comisuras hacia abajo,
cejas levantadas) comparados con tu cara en reposo, y los suaviza durante unos segundos.
La misma lógica está en index.html (web) para que las dos versiones digan lo mismo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median

# clave -> (nombre, explicación corta)
MOODS: dict[str, tuple[str, str]] = {
    "happy": ("Contento", "Sonríes: se te ve de buen humor."),
    "calm": ("Tranquilo", "Expresión relajada, sin gestos de tensión."),
    "focus": ("Concentrado", "Frunces un poco el ceño, como cuando te concentras."),
    "tense": ("Tenso", "Ceño fruncido y labios apretados. Suelta los hombros y respira hondo."),
    "low": ("Desanimado", "Comisuras hacia abajo y cejas caídas. Una pausa corta puede ayudar."),
    "surprise": ("Sorprendido", "Cejas arriba y ojos muy abiertos."),
}
MOOD_ORDER = ["happy", "calm", "focus", "tense", "low", "surprise"]
MOOD_COLORS = {"happy": "#0c8f86", "calm": "#7fb8d6", "focus": "#2a4a68", "tense": "#d0607a",
               "low": "#6a4cc0", "surprise": "#b86e0b"}

FEATURES = ("smile", "frown", "bdown", "binner", "bouter", "press", "sneer", "wide")
CAL_S = 10          # segundos para aprender tu cara en reposo
CAL_MIN = 30        # fotogramas mínimos para la referencia
ALPHA = 0.08        # suavizado por fotograma (~10 fps → unos 1-2 s)
MIN_SCORE = 0.35    # por debajo, «Tranquilo»
HOLD_TICKS = 3      # segundos que una emoción nueva debe mantenerse para cambiar la etiqueta


def _cl(v: float) -> float:
    return max(0.0, min(1.0, v))


def features(blend: dict[str, float] | None) -> dict[str, float] | None:
    """Rasgos del gesto (0-1) a partir de los blendshapes de MediaPipe."""
    if not blend or "mouthSmileLeft" not in blend:
        return None

    def avg(a: str, b: str) -> float:
        return (blend.get(a, 0.0) + blend.get(b, 0.0)) / 2

    return {
        "smile": avg("mouthSmileLeft", "mouthSmileRight"),
        "frown": avg("mouthFrownLeft", "mouthFrownRight"),
        "bdown": avg("browDownLeft", "browDownRight"),
        "binner": blend.get("browInnerUp", 0.0),
        "bouter": avg("browOuterUpLeft", "browOuterUpRight"),
        "press": avg("mouthPressLeft", "mouthPressRight"),
        "sneer": avg("noseSneerLeft", "noseSneerRight"),
        "wide": avg("eyeWideLeft", "eyeWideRight"),
    }


def scores(d: dict[str, float]) -> dict[str, float]:
    """Intensidad (0-1) de cada emoción a partir de los rasgos ya restada tu cara en reposo."""
    happy = _cl(d["smile"] / 0.30)
    tense = _cl((d["bdown"] + 0.8 * d["press"] + d["sneer"]) / 0.40)
    focus = _cl(d["bdown"] / 0.15) * (1 - tense)
    low = _cl((d["frown"] + 0.6 * d["binner"]) / 0.25) * (1 - happy)
    surprise = _cl((d["wide"] + 0.6 * d["binner"] + 0.6 * d["bouter"]) / 0.40) * (1 - tense)
    return {"happy": happy, "focus": focus, "tense": tense, "low": low, "surprise": surprise}


def top_mood(sc: dict[str, float]) -> str:
    k = max(sc, key=lambda x: sc[x])
    return k if sc[k] >= MIN_SCORE else "calm"


def valence(sc: dict[str, float]) -> int:
    """Ánimo de 0 (bajo) a 100 (bueno); 50 es neutro."""
    v = 50 + 45 * sc.get("happy", 0) - 30 * sc.get("tense", 0) - 40 * sc.get("low", 0) + 5 * sc.get("surprise", 0)
    return round(max(0.0, min(100.0, v)))


@dataclass
class MoodReading:
    calib_left: int = 0                               # segundos que faltan para la referencia (0 = lista)
    scores: dict[str, float] = field(default_factory=dict)


class MoodTracker:
    """Aprende tu cara en reposo durante unos segundos y suaviza las emociones fotograma a fotograma."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.t0: float | None = None
        self.cal: list[dict[str, float]] = []
        self.base: dict[str, float] | None = None
        self.ema: dict[str, float] | None = None

    def feed(self, blend: dict[str, float] | None, jaw: float | None, now: float) -> None:
        f = features(blend)
        if f is None or (jaw is not None and jaw > 0.5):   # bostezo o boca muy abierta: no cuenta
            return
        if self.base is None:
            if self.t0 is None:
                self.t0 = now
            self.cal.append(f)
            if now - self.t0 >= CAL_S and len(self.cal) >= CAL_MIN:
                self.base = {k: median(x[k] for x in self.cal) for k in FEATURES}
                self.cal = []
            return
        # si ahora estás más relajado que en la referencia, la referencia baja poco a poco
        for k in FEATURES:
            if f[k] < self.base[k]:
                self.base[k] += (f[k] - self.base[k]) * 0.01
        sc = scores({k: max(0.0, f[k] - self.base[k]) for k in FEATURES})
        if self.ema is None:
            self.ema = sc
        else:
            self.ema = {k: self.ema[k] * (1 - ALPHA) + sc[k] * ALPHA for k in sc}

    def reading(self, now: float) -> MoodReading:
        if self.base is None:
            left = CAL_S - (0 if self.t0 is None else now - self.t0)
            return MoodReading(calib_left=max(1, int(left + 0.999)))
        return MoodReading(scores=dict(self.ema or {}))


class MoodLabeler:
    """Convierte las intensidades en una etiqueta estable: solo cambia si la nueva dura HOLD_TICKS lecturas."""

    def __init__(self) -> None:
        self.label: str | None = None
        self.cand: str | None = None
        self.n = 0

    def update(self, sc: dict[str, float]) -> str:
        k = top_mood(sc)
        if self.label is None or k == self.label:
            self.label, self.cand, self.n = k, None, 0
        elif k == self.cand:
            self.n += 1
            if self.n >= HOLD_TICKS:
                self.label, self.cand, self.n = k, None, 0
        else:
            self.cand, self.n = k, 1
        return self.label
