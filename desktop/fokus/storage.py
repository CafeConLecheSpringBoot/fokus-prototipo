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
CREATE INDEX IF NOT EXISTS ix_measurement_session ON measurement(session_id);
"""


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)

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
                "INSERT INTO session (start_at, source_mode, sample) VALUES (?, ?, ?)",
                (_iso(start), mode, int(sample)))
        return int(cur.lastrowid)

    def add_measurement(self, session_id: int, at: datetime, p: dict[str, Any]) -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO measurement (session_id, captured_at, distance_cm, light_estimate,"
                " posture_score, fatigue_score, quality_flags) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (session_id, _iso(at), p.get("distanceCm"), p.get("lightEstimate"),
                 p.get("postureScore"), p.get("fatigueScore"), json.dumps(p.get("qualityFlags") or {})))
        return int(cur.lastrowid)

    def add_alert(self, session_id: int, kind: str, at: datetime, measurement_id: int | None = None) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO alert (session_id, measurement_id, type, raised_at, recommendation)"
                " VALUES (?, ?, ?, ?, ?)",
                (session_id, measurement_id, kind, _iso(at), ALERTS[kind][2]))

    def end_session(self, session_id: int, end: datetime, duration_s: int,
                    present_s: int | None, posture_fav: float | None) -> None:
        with self.db:
            n = self.db.execute("SELECT COUNT(*) FROM alert WHERE session_id = ?", (session_id,)).fetchone()[0]
            self.db.execute(
                "UPDATE session SET end_at = ?, duration_s = ?, present_s = ?, posture_fav = ?,"
                " alert_count = ? WHERE id = ?",
                (_iso(end), duration_s, present_s, posture_fav, n, session_id))

    def discard_session(self, session_id: int) -> None:
        with self.db:
            self.db.execute("DELETE FROM session WHERE id = ?", (session_id,))

    def sessions_since(self, since: datetime) -> list[dict[str, Any]]:
        rows = self.db.execute(
            "SELECT * FROM session WHERE start_at >= ? AND end_at IS NOT NULL ORDER BY start_at DESC",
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
                "counts": counts, "sample": bool(r["sample"]),
            })
        return out

    def has_samples(self) -> bool:
        return self.db.execute("SELECT 1 FROM session WHERE sample = 1 LIMIT 1").fetchone() is not None

    def delete_samples(self) -> None:
        with self.db:
            self.db.execute("DELETE FROM session WHERE sample = 1")

    def seed_samples_if_empty(self, now: datetime) -> None:
        """Seis sesiones de ejemplo en los días anteriores, marcadas como sample."""
        if self.db.execute("SELECT 1 FROM session LIMIT 1").fetchone():
            return
        data = [(3, 1, 2, 1, 108, 82), (5, 2, 1, 3, 135, 74), (2, 0, 1, 2, 96, 88),
                (6, 3, 4, 4, 152, 69), (1, 1, 0, 1, 64, 91), (4, 2, 2, 2, 121, 79)]
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        for i, (d, li, po, br, mins, fav) in enumerate(data):
            start = midnight - timedelta(days=6 - i) + timedelta(hours=9 + i % 3, minutes=15)
            sid = self.start_session(start, "ESP32" if i % 4 == 3 else "WEBCAM", sample=True)
            for kind, n in (("dist", d), ("light", li), ("post", po), ("brk", br)):
                for j in range(n):
                    self.add_alert(sid, kind, start + timedelta(minutes=10 + j * 17))
            self.end_session(sid, start + timedelta(minutes=mins), mins * 60,
                             round(mins * 60 * (0.84 + i % 3 * 0.05)), fav)
