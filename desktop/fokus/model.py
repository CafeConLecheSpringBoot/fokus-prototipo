"""Tipos compartidos: ajustes, tipos de alerta y lectura de una fuente."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from typing import Any

# tipo -> (nombre, mensaje, recomendación, color)
ALERTS: dict[str, tuple[str, str, str, str]] = {
    "dist": ("Distancia", "Demasiado cerca de la pantalla", "Aléjate hasta unos 60 cm o más.", "#0f9a91"),
    "light": ("Iluminación", "Luz insuficiente", "Enciende una luz o acércate a una ventana.", "#e0912a"),
    "post": ("Postura", "Postura mantenida incorrecta", "Endereza la espalda y sube la cabeza.", "#d14f4f"),
    "brk": ("Descanso", "Toca descanso", "Levántate y estira unos minutos.", "#2a4a68"),
    "sleep": ("Sueño", "¿Te estás durmiendo?",
              "Llevas los ojos cerrados varios segundos. Levántate, bebe agua o para un momento.", "#6a4cc0"),
    "fatigue": ("Cansancio", "Señales de cansancio",
                "Párpados pesados o bostezos seguidos. Haz una pausa de 5 minutos.", "#7a8c9c"),
}

SOURCE_MODES = {"cam": "WEBCAM", "sim": "SIMULATED", "esp": "ESP32"}
SOURCE_TITLES = {
    "cam": "Webcam · procesamiento local",
    "sim": "Simulación",
    "esp": "ESP32 + sensores (simulado)",
}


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
