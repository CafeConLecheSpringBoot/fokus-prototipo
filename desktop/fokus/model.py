"""Tipos compartidos: ajustes, tipos de alerta y lectura de una fuente."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from typing import Any

# tipo -> (nombre, mensaje, recomendación, color)
ALERTS: dict[str, tuple[str, str, str, str]] = {
    "dist": ("Distancia", "Estás muy cerca de la pantalla",
             "Échate un poco hacia atrás: lo ideal es más de 60 cm.", "#0c8f86"),
    "light": ("Luz", "Hay poca luz", "Enciende una lámpara o abre la persiana para no forzar la vista.", "#b86e0b"),
    "post": ("Postura", "Te estás encorvando", "Apoya la espalda, baja los hombros y sube la cabeza.", "#c43d3d"),
    "head": ("Cabeza", "Tienes la cabeza girada",
             "Pon la pantalla justo delante de ti para no forzar el cuello.", "#2a4a68"),
    "brk": ("Descanso", "Hora de descansar", "Levántate, estira y mira lejos unos minutos.", "#9aa9b8"),
    "sleep": ("Sueño", "¿Te estás durmiendo?",
              "Llevas varios segundos con los ojos cerrados. Levántate o bebe agua.", "#6a4cc0"),
    "fatigue": ("Cansancio", "Se te ve cansado",
                "Haz una pausa de 5 minutos: camina un poco o mira por la ventana.", "#a07ce0"),
    "mood": ("Tensión", "Llevas un rato con el gesto tenso",
             "Suelta los hombros, relaja la mandíbula y respira hondo tres veces.", "#d0607a"),
}

# Sensibilidad de los avisos: espera, repetición, nivel de cansancio y ojos cerrados.
SENS: dict[str, dict[str, Any]] = {
    "suave": {"persist_s": 20, "cooldown_s": 120, "fat_max": 70, "sleep_s": 3},
    "normal": {"persist_s": 10, "cooldown_s": 60, "fat_max": 60, "sleep_s": 2},
    "estricta": {"persist_s": 5, "cooldown_s": 30, "fat_max": 50, "sleep_s": 1.5},
}
SENS_NOTES = {
    "suave": "Avisa cuando un problema dura 20 s y repite como mucho cada 2 minutos.",
    "normal": "Avisa cuando un problema dura 10 s y repite como mucho cada minuto. Recomendado.",
    "estricta": "Avisa a los 5 s y repite cada 30 s. Útil para corregir un hábito concreto.",
    "custom": "Has cambiado valores en Opciones avanzadas.",
}
POMOS = [(25, 5), (50, 10), (90, 15)]

SOURCE_MODES = {"cam": "WEBCAM", "sim": "SIMULATED", "esp": "ESP32"}
SOURCE_TITLES = {
    "cam": "Con mi cámara",
    "sim": "Modo demostración",
    "esp": "Sensores ESP32",
}
SOURCE_HELP = {
    "cam": "Recomendado. Mide distancia, luz, postura, cabeza, cansancio y ánimo con la webcam.",
    "sim": "Sin cámara. Simulas situaciones para ver cómo funciona.",
    "esp": "Distancia, luz y postura con sensores (aquí, simulados). No ve la cabeza ni los ojos.",
}
SOURCE_SHORT = {"WEBCAM": "Cámara", "SIMULATED": "Demostración", "ESP32": "Sensores"}


@dataclass
class Settings:
    min_dist: float = 60
    min_light: float = 35
    pos_min: float = 70
    pomo_min: int = 25
    break_min: int = 5
    persist_s: int = 10
    cooldown_s: int = 60
    sleep_s: float = 2
    fat_max: float = 60
    away_s: int = 30
    head_max: float = 25
    sens: str = "normal"
    welcomed: bool = False
    alerts: bool = True
    sound: bool = True
    source: str = "sim"
    camera_index: int = 0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Settings":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FatigueReading:
    calib_left: int = 0          # segundos que faltan para tener línea base (0 = lista)
    closed_for: float = 0.0      # segundos seguidos con los ojos cerrados
    perclos: float = 0.0         # % del último minuto con los ojos casi cerrados
    blink_rate: float = 0.0      # parpadeos por minuto
    blink_ms: float = 0.0        # duración media del parpadeo
    long_blinks: float = 0.0     # parpadeos de 300 ms o más, por minuto
    micro: int = 0               # microsueños en 5 minutos
    yawns: int = 0               # bostezos en 5 minutos
    nods: int = 0                # cabezadas en 5 minutos
    valid: float = 1.0           # fracción de fotogramas útiles (mirando a la pantalla)


@dataclass
class Reading:
    dist: float | None
    light: float | None
    post: float | None
    present: bool
    fatigue: FatigueReading | None
    flags: dict[str, Any] = field(default_factory=dict)
    # orientación de la cabeza en grados: yaw/pitch/roll respecto a tu posición de referencia
    # (+ = hacia tu izquierda / hacia abajo / ladeada a tu izquierda) y cam_yaw/cam_pitch respecto a la cámara
    head: dict[str, float] | None = None
    # estado de ánimo aproximado (mood.MoodReading) o None si no se ve la cara
    mood: Any = None
