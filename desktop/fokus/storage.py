"""Persistencia local en SQLite, siguiendo el modelo de datos del diseño.

session 1:N measurement 1:N alert; app_settings y calibration son filas únicas.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .model import ALERTS, Settings
from .mood import MOODS

SCHEMA = """
CREATE TABLE IF NOT EXISTS session (
    id          INTEGER PRIMARY KEY,
    start_at    TEXT NOT NULL,
    end_at      TEXT,
    source_mode TEXT NOT NULL,
    alert_count INTEGER NOT NULL DEFAULT 0,
    duration_s  INTEGER,
    present_s   INTEGER,
    posture_fav REAL,
    sample      INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS measurement (
    id             INTEGER PRIMARY KEY,
    session_id     INTEGER NOT NULL REFERENCES session(id) ON DELETE CASCADE,
    captured_at    TEXT NOT NULL,
    distance_cm    REAL,
    light_estimate REAL,
    posture_score  REAL,
    fatigue_score  REAL,
    quality_flags  TEXT
);
CREATE TABLE IF NOT EXISTS alert (
    id             INTEGER PRIMARY KEY,
    session_id     INTEGER NOT NULL REFERENCES session(id) ON DELETE CASCADE,
    measurement_id INTEGER REFERENCES measurement(id) ON DELETE SET NULL,
    type           TEXT NOT NULL,
    raised_at      TEXT NOT NULL,
    recommendation TEXT
);
CREATE TABLE IF NOT EXISTS app_settings (
    id   INTEGER PRIMARY KEY CHECK (id = 1),
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calibration (
    id   INTEGER PRIMARY KEY CHECK (id = 1),
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_alert_session ON alert(session_id);
CREATE INDEX IF NOT EXISTS ix_session_start ON session(start_at);
CREATE INDEX IF NOT EXISTS ix_measurement_session ON measurement(session_id);
"""


# Columnas añadidas en la v0.2 (las bases de datos de la v0.1 se migran al abrirlas).
MIGRATIONS = [
    ("session", "avg_dist", "REAL"), ("session", "avg_light", "REAL"), ("session", "avg_post", "REAL"),
    ("session", "avg_fat", "REAL"), ("session", "front_pct", "REAL"), ("session", "turned_s", "INTEGER"),
    ("session", "live", "INTEGER NOT NULL DEFAULT 0"),
    ("measurement", "present", "INTEGER"), ("measurement", "head_yaw", "REAL"),
    ("measurement", "head_pitch", "REAL"), ("measurement", "head_roll", "REAL"),
    ("measurement", "head_pose", "TEXT"),
    # v0.3: estado de ánimo
    ("session", "avg_mood", "REAL"), ("session", "top_mood", "TEXT"), ("session", "mood_mix", "TEXT"),
    ("measurement", "mood", "TEXT"), ("measurement", "mood_valence", "REAL"),
]


# ánimo de las sesiones de ejemplo: (medio, dominante, segundos por ánimo)
SAMPLE_MOODS = [
    (58, "calm", {"calm": 3600, "happy": 1500, "focus": 1200, "tense": 180}),
    (47, "focus", {"focus": 3900, "calm": 2600, "tense": 1100, "happy": 500}),
    (63, "happy", {"happy": 2500, "calm": 2300, "focus": 800}),
    (50, "calm", {}),
    (66, "happy", {"happy": 1900, "calm": 1500, "surprise": 200}),
    (44, "focus", {"focus": 3000, "tense": 1700, "calm": 1900, "low": 600}),
]


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)
        for table, col, kind in MIGRATIONS:
            cols = {r["name"] for r in self.db.execute(f"PRAGMA table_info({table})")}
            if col not in cols:
                self.db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {kind}")
        self.db.commit()

    # ajustes y calibración
    def load_settings(self) -> Settings:
        row = self.db.execute("SELECT data FROM app_settings WHERE id = 1").fetchone()
        return Settings.from_dict(json.loads(row["data"])) if row else Settings()

    def save_settings(self, s: Settings) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO app_settings (id, data) VALUES (1, ?)",
                            (json.dumps(s.to_dict()),))

    def load_calibration(self) -> dict[str, Any] | None:
        row = self.db.execute("SELECT data FROM calibration WHERE id = 1").fetchone()
        return json.loads(row["data"]) if row else None

    def save_calibration(self, cal: dict[str, Any] | None) -> None:
        with self.db:
            if cal is None:
                self.db.execute("DELETE FROM calibration")
            else:
                self.db.execute("INSERT OR REPLACE INTO calibration (id, data) VALUES (1, ?)",
                                (json.dumps(cal),))

    # sesiones
    def start_session(self, start: datetime, mode: str, sample: bool = False) -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO session (start_at, source_mode, sample, live) VALUES (?, ?, ?, ?)",
                (_iso(start), mode, int(sample), int(not sample)))
        return int(cur.lastrowid)

    def add_measurement(self, session_id: int, at: datetime, p: dict[str, Any]) -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO measurement (session_id, captured_at, distance_cm, light_estimate,"
                " posture_score, fatigue_score, quality_flags, present, head_yaw, head_pitch, head_roll,"
                " head_pose, mood, mood_valence) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (session_id, _iso(at), p.get("distanceCm"), p.get("lightEstimate"),
                 p.get("postureScore"), p.get("fatigueScore"), json.dumps(p.get("qualityFlags") or {}),
                 None if p.get("present") is None else int(bool(p.get("present"))),
                 p.get("headYawDeg"), p.get("headPitchDeg"), p.get("headRollDeg"), p.get("headPose"),
                 p.get("moodLabel"), p.get("moodValence")))
        return int(cur.lastrowid)

    def add_alert(self, session_id: int, kind: str, at: datetime, measurement_id: int | None = None) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO alert (session_id, measurement_id, type, raised_at, recommendation)"
                " VALUES (?, ?, ?, ?, ?)",
                (session_id, measurement_id, kind, _iso(at), ALERTS[kind][2]))

    def update_session(self, session_id: int, at: datetime, duration_s: int, present_s: int | None,
                       posture_fav: float | None, stats: dict[str, Any] | None = None, live: bool = False) -> None:
        """Guarda el estado de la sesión. Se llama cada pocos segundos mientras dura (live=True)
        y al terminar (live=False): si la app se cierra de golpe, lo medido no se pierde."""
        st = stats or {}
        with self.db:
            n = self.db.execute("SELECT COUNT(*) FROM alert WHERE session_id = ?", (session_id,)).fetchone()[0]
            self.db.execute(
                "UPDATE session SET end_at = ?, duration_s = ?, present_s = ?, posture_fav = ?, alert_count = ?,"
                " avg_dist = ?, avg_light = ?, avg_post = ?, avg_fat = ?, front_pct = ?, turned_s = ?, live = ?,"
                " avg_mood = ?, top_mood = ?, mood_mix = ? WHERE id = ?",
                (_iso(at), duration_s, present_s, posture_fav, n, st.get("avg_dist"), st.get("avg_light"),
                 st.get("avg_post"), st.get("avg_fat"), st.get("front_pct"), st.get("turned_s"), int(live),
                 st.get("avg_mood"), st.get("top_mood"),
                 json.dumps(st["mood_mix"]) if st.get("mood_mix") else None, session_id))

    def end_session(self, session_id: int, end: datetime, duration_s: int,
                    present_s: int | None, posture_fav: float | None, stats: dict[str, Any] | None = None) -> None:
        self.update_session(session_id, end, duration_s, present_s, posture_fav, stats, live=False)

    def close_open_sessions(self) -> None:
        """Al arrancar: las sesiones que quedaron abiertas (cierre inesperado) se dan por terminadas;
        las que no llegaron a guardar nada se borran."""
        with self.db:
            self.db.execute("DELETE FROM session WHERE live = 1 AND duration_s IS NULL")
            self.db.execute("UPDATE session SET live = 0 WHERE live = 1")

    def discard_session(self, session_id: int) -> None:
        with self.db:
            self.db.execute("DELETE FROM session WHERE id = ?", (session_id,))

    def sessions_since(self, since: datetime) -> list[dict[str, Any]]:
        rows = self.db.execute(
            "SELECT * FROM session WHERE start_at >= ? AND duration_s IS NOT NULL ORDER BY start_at DESC",
            (_iso(since),)).fetchall()
        out = []
        for r in rows:
            counts = {k: 0 for k in ALERTS}
            for a in self.db.execute("SELECT type, COUNT(*) n FROM alert WHERE session_id = ? GROUP BY type",
                                     (r["id"],)):
                counts[a["type"]] = a["n"]
            out.append({
                "id": r["id"], "start": datetime.fromisoformat(r["start_at"]), "source": r["source_mode"],
                "duration_s": r["duration_s"] or 0, "present_s": r["present_s"], "fav": r["posture_fav"],
                "counts": counts, "sample": bool(r["sample"]), "live": bool(r["live"]),
                "avg_dist": r["avg_dist"], "avg_light": r["avg_light"], "avg_post": r["avg_post"],
                "avg_fat": r["avg_fat"], "front_pct": r["front_pct"], "turned_s": r["turned_s"],
                "avg_mood": r["avg_mood"], "top_mood": r["top_mood"],
                "mood_mix": json.loads(r["mood_mix"]) if r["mood_mix"] else {},
            })
        return out

    def last_session_minutes(self) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
        """Última sesión real y sus medidas agrupadas por minuto (postura, cabeza de frente, cansancio)."""
        row = self.db.execute("SELECT * FROM session WHERE sample = 0 AND duration_s IS NOT NULL"
                              " ORDER BY start_at DESC LIMIT 1").fetchone()
        if row is None:
            return None, []
        mins = []
        for m in self.db.execute(
                "SELECT substr(captured_at, 1, 16) AS t, AVG(posture_score) AS p, AVG(fatigue_score) AS f,"
                " AVG(mood_valence) AS a,"
                " AVG(distance_cm) AS d,"
                " 100.0 * SUM(CASE WHEN head_pose IN ('front', 'down') THEN 1 ELSE 0 END)"
                "   / NULLIF(SUM(CASE WHEN head_pose IS NOT NULL THEN 1 ELSE 0 END), 0) AS h"
                " FROM measurement WHERE session_id = ? GROUP BY t ORDER BY t", (row["id"],)):
            mins.append({"t": datetime.fromisoformat(m["t"]), "p": m["p"], "f": m["f"], "d": m["d"], "h": m["h"],
                         "a": m["a"]})
        info = {"start": datetime.fromisoformat(row["start_at"]), "duration_s": row["duration_s"],
                "live": bool(row["live"])}
        return info, mins

    def delete_all(self) -> None:
        with self.db:
            self.db.execute("DELETE FROM session")

    def export_csv(self, path: str | Path) -> int:
        """Exporta todas las sesiones a CSV (separado por comas, UTF-8 con BOM para Excel)."""
        import csv
        rows = self.sessions_since(datetime(1970, 1, 1))
        kinds = list(ALERTS)
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["inicio", "fuente", "duracion_s", "presente_s", "avisos", *kinds, "buena_postura_pct",
                        "distancia_media_cm", "luz_media", "postura_media", "cabeza_frente_pct",
                        "cabeza_girada_s", "cansancio_medio", "animo_medio", "animo_dominante",
                        *(f"animo_{k}_s" for k in MOODS), "ejemplo"])
            for r in sorted(rows, key=lambda x: x["start"]):
                w.writerow([r["start"].isoformat(), r["source"], r["duration_s"], r["present_s"],
                            sum(r["counts"].values()), *(r["counts"].get(k, 0) for k in kinds), r["fav"],
                            r["avg_dist"], r["avg_light"], r["avg_post"], r["front_pct"], r["turned_s"],
                            r["avg_fat"], r["avg_mood"], r["top_mood"],
                            *(r["mood_mix"].get(k, 0) for k in MOODS), int(r["sample"])])
        return len(rows)

    def has_samples(self) -> bool:
        return self.db.execute("SELECT 1 FROM session WHERE sample = 1 LIMIT 1").fetchone() is not None

    def delete_samples(self) -> None:
        with self.db:
            self.db.execute("DELETE FROM session WHERE sample = 1")

    def seed_samples_if_empty(self, now: datetime) -> None:
        """Seis sesiones de ejemplo en los días anteriores, marcadas como sample."""
        if self.db.execute("SELECT 1 FROM session LIMIT 1").fetchone():
            return
        data = [(3, 1, 2, 1, 108, 82, 66, 78, 22), (5, 2, 1, 3, 135, 74, 61, 70, 31),
                (2, 0, 1, 2, 96, 88, 68, 84, 18), (6, 3, 4, 4, 152, 69, 57, 63, 38),
                (1, 1, 0, 1, 64, 91, 70, 88, 15), (4, 2, 2, 2, 121, 79, 63, 75, 27)]
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        for i, (d, li, po, br, mins, fav, dist, front, fat) in enumerate(data):
            start = midnight - timedelta(days=6 - i) + timedelta(hours=9 + i % 3, minutes=15)
            sid = self.start_session(start, "ESP32" if i % 4 == 3 else "WEBCAM", sample=True)
            for kind, n in (("dist", d), ("light", li), ("post", po), ("brk", br), ("head", i % 3)):
                for j in range(n):
                    self.add_alert(sid, kind, start + timedelta(minutes=10 + j * 17))
            esp = i % 4 == 3
            self.end_session(sid, start + timedelta(minutes=mins), mins * 60,
                             round(mins * 60 * (0.84 + i % 3 * 0.05)), fav,
                             {"avg_dist": dist, "avg_post": fav - 6, "front_pct": None if esp else front,
                              "avg_fat": None if esp else fat,
                              **({} if esp else {"avg_mood": SAMPLE_MOODS[i][0], "top_mood": SAMPLE_MOODS[i][1],
                                                 "mood_mix": SAMPLE_MOODS[i][2]})})
