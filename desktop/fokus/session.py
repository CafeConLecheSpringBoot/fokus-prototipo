"""Una sesión de trabajo: lectura → adaptador (JSON) → reglas → persistencia.

No depende de Qt: la interfaz llama a tick() una vez por segundo.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

from .face import head_info
from .fatigue import fatigue_score
from .model import ALERTS, Reading, Settings
from .mood import MOODS, MoodLabeler, valence
from .rules import Pomodoro, RuleEngine
from .storage import Store

MEASURE_EVERY_S = 5
SAVE_EVERY_S = 10


@dataclass
class TickResult:
    payload: dict
    raised: list[str] = field(default_factory=list)
    away: bool = False
    why: list[str] = field(default_factory=list)
    returned_after: float | None = None
    break_over: bool = False
    head: tuple[str, bool, str, str] | None = None
    head_cam: tuple[float | None, float | None] = (None, None)
    mood_calib: int = 0


class Session:
    def __init__(self, store: Store, settings: Settings, mode: str, start: datetime):
        self.store = store
        self.settings = settings
        self.mode = mode
        self.start = start
        self.id = store.start_session(start, mode)
        self.sec = 0
        self.pomo = Pomodoro(settings.pomo_min, settings.break_min)
        self.rules = RuleEngine()
        self.counts = {k: 0 for k in ALERTS}
        self.alerts: list[tuple[str, datetime]] = []
        self.series: deque[float | None] = deque(maxlen=180)
        self.n = self.fav = 0
        self.present_s = self.away_s = 0
        self.away_since: float | None = None
        self.streak = 0
        self.fs: float | None = None
        self.ema: dict[str, float | None] = {}
        self.paused = False
        # sumas para las medias que se guardan con la sesión
        self.agg = {"d": 0.0, "dn": 0, "l": 0.0, "ln": 0, "p": 0.0, "pn": 0, "f": 0.0, "fn": 0,
                    "hn": 0, "front": 0, "turned": 0, "m": 0.0, "mn": 0}
        self.mood_s = {k: 0 for k in MOODS}     # segundos con cada ánimo
        self.mood_label = MoodLabeler()
        self.mood_sc: dict[str, float] | None = None

    def stats(self) -> dict:
        a = self.agg
        avg = lambda s_, n: round(s_ / n, 1) if n else None  # noqa: E731
        return {"avg_dist": avg(a["d"], a["dn"]), "avg_light": avg(a["l"], a["ln"]),
                "avg_post": avg(a["p"], a["pn"]), "avg_fat": avg(a["f"], a["fn"]),
                "front_pct": round(a["front"] / a["hn"] * 100) if a["hn"] else None, "turned_s": a["turned"],
                "avg_mood": avg(a["m"], a["mn"]), "top_mood": self.top_mood(),
                "mood_mix": {k: v for k, v in self.mood_s.items() if v}}

    def top_mood(self) -> str | None:
        k = max(self.mood_s, key=lambda x: self.mood_s[x])
        return k if self.mood_s[k] else None

    def fav_pct(self) -> float | None:
        return round(self.fav / self.n * 100) if self.n else None

    def save(self, wall: datetime, live: bool = True) -> None:
        if self.sec >= 5:
            self.store.update_session(self.id, wall, self.sec, self.present_s, self.fav_pct(), self.stats(), live)

    def _smooth(self, key: str, v: float | None) -> float | None:
        if v is None:
            self.ema[key] = None
            return None
        prev = self.ema.get(key)
        self.ema[key] = v if prev is None else prev * 0.6 + v * 0.4
        return self.ema[key]

    def tick(self, r: Reading, now: float, wall: datetime) -> TickResult:
        s = self.settings
        self.sec += 1
        raised: list[str] = []
        res = TickResult(payload={})

        ev = self.pomo.tick()
        if ev == "break":
            raised.append("brk")
        elif ev == "work":
            res.break_over = True

        if r.present:
            self.present_s += 1
            self.streak += 1
            if self.away_since is not None and now - self.away_since >= 60:
                res.returned_after = now - self.away_since
            self.away_since = None
        else:
            self.away_s += 1
            if self.away_since is None:
                self.away_since = now
        res.away = self.away_since is not None and now - self.away_since >= s.away_s
        if res.away:
            self.streak = 0

        dist, light, post = (self._smooth("d", r.dist), self._smooth("l", r.light), self._smooth("p", r.post))
        h = r.head or {}
        hy, hp_, hr = (self._smooth("hy", h.get("yaw")), self._smooth("hp", h.get("pitch")),
                       self._smooth("hr", h.get("roll")))
        hcy, hcp = self._smooth("hcy", h.get("cam_yaw")), self._smooth("hcp", h.get("cam_pitch"))
        info = head_info(hy, hp_, hr, s.head_max)
        res.head, res.head_cam = info, (hcy, hcp)
        f = r.fatigue
        p = {
            "sessionId": self.id, "capturedAt": wall.astimezone().isoformat(timespec="seconds"),
            "sourceMode": self.mode, "present": r.present,
            "distanceCm": None if dist is None else round(dist, 1),
            "lightEstimate": None if light is None else round(light),
            "postureScore": None if post is None else round(post),
            "headYawDeg": None if hy is None else round(hy), "headPitchDeg": None if hp_ is None else round(hp_),
            "headRollDeg": None if hr is None else round(hr),
            "headToCameraDeg": None if hcy is None else round((hcy ** 2 + (hcp or 0) ** 2) ** 0.5),
            "headPose": info[0] if info else None,
            "fatigueScore": None, "eyesClosedSec": None, "perclos": None, "blinkRate": None,
            "blinkMs": None, "longBlinksMin": None, "microsleeps5m": None, "yawns5m": None, "nods5m": None,
            "moodLabel": None, "moodValence": None, "moodScores": None,
            "qualityFlags": dict(r.flags),
        }
        if f is not None and not f.calib_left:
            score, res.why = fatigue_score(f, self.streak / 60)
            self.fs = score if self.fs is None else self.fs * 0.9 + score * 0.1
            p.update(fatigueScore=round(self.fs), eyesClosedSec=round(f.closed_for, 1), perclos=round(f.perclos),
                     blinkRate=round(f.blink_rate), blinkMs=round(f.blink_ms),
                     longBlinksMin=round(f.long_blinks, 1), microsleeps5m=f.micro, yawns5m=f.yawns, nods5m=f.nods)
            p["qualityFlags"]["eyeDataValid"] = round(f.valid, 2)
        m = r.mood if r.present else None
        if m is not None and m.calib_left:
            res.mood_calib = m.calib_left
        elif m is not None and m.scores:
            prev = self.mood_sc
            self.mood_sc = dict(m.scores) if prev is None else {k: prev[k] * 0.5 + m.scores[k] * 0.5 for k in m.scores}
            lab = self.mood_label.update(self.mood_sc)
            p.update(moodLabel=lab, moodValence=valence(self.mood_sc),
                     moodScores={k: round(v, 2) for k, v in self.mood_sc.items()})
        res.payload = p

        raised += self.rules.evaluate(p, s, now, r.present)
        self.series.append(p["distanceCm"])
        if p["postureScore"] is not None:
            self.n += 1
            if p["postureScore"] >= s.pos_min:
                self.fav += 1
        a = self.agg
        for key, v, cond in (("d", p["distanceCm"], True), ("l", p["lightEstimate"], r.present),
                             ("p", p["postureScore"], True), ("f", p["fatigueScore"], True),
                             ("m", p["moodValence"], True)):
            if v is not None and cond:
                a[key] += v
                a[key + "n"] += 1
        if info:
            a["hn"] += 1
            a["front"] += info[0] in ("front", "down")
            a["turned"] += info[1]
        if p["moodLabel"]:
            self.mood_s[p["moodLabel"]] += 1

        mid = None
        if raised or self.sec % MEASURE_EVERY_S == 0:
            mid = self.store.add_measurement(self.id, wall, p)
        for k in raised:
            self.counts[k] += 1
            self.alerts.insert(0, (k, wall))
            self.store.add_alert(self.id, k, wall, mid)
        del self.alerts[20:]
        if raised or self.sec % SAVE_EVERY_S == 0:
            self.save(wall)
        res.raised = raised
        return res

    def end(self, wall: datetime) -> dict:
        if self.sec < 5:
            self.store.discard_session(self.id)
            return {"saved": False}
        self.save(wall, live=False)
        return {"saved": True, "duration_s": self.sec, "alerts": sum(self.counts.values())}
