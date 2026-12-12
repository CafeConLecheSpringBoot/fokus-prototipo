"""Motor de reglas (persistencia, enfriamiento e histéresis) y Pomodoro."""
from __future__ import annotations

from dataclasses import dataclass

from .model import Settings


@dataclass
class _State:
    since: float | None = None
    last: float | None = None
    persist: float = 0


class RuleEngine:
    """Avisa cuando un problema dura `persist` s, como mucho una vez cada `cooldown` s.

    Un problema solo se da por resuelto al cruzar el umbral con margen (histéresis):
    entre `bad` y `ok` el contador sigue donde estaba.
    """

    def __init__(self) -> None:
        self.state: dict[str, _State] = {}
        self.muted: dict[str, float] = {}   # tipo -> silenciado hasta (segundos monotónicos)
        self.dnd_until = 0.0                # «No molestar»: todo salvo el aviso de sueño

    def mute(self, key: str, until: float) -> None:
        self.muted[key] = until

    def is_muted(self, key: str, now: float) -> bool:
        return key != "sleep" and (self.muted.get(key, 0) > now or self.dnd_until > now)

    def check(self, key: str, value: float | None, bad: bool, ok: bool,
              now: float, persist: float, cooldown: float) -> bool:
        st = self.state.setdefault(key, _State())
        st.persist = persist
        if value is None or self.is_muted(key, now):
            st.since = None
            return False
        if bad:
            if st.since is None:
                st.since = now
            if now - st.since >= persist and (st.last is None or now - st.last >= cooldown):
                st.last = now
                return True
        elif ok:
            st.since = None
        return False

    def watching(self, key: str, now: float) -> float | None:
        """Segundos que lleva un problema sin haber avisado aún (para mostrar «6/10 s»)."""
        st = self.state.get(key)
        if st is None or st.since is None:
            return None
        if st.last is not None and st.last >= st.since:
            return None
        return now - st.since

    def evaluate(self, p: dict, s: Settings, now: float, present: bool) -> list[str]:
        raised = []
        d, lt, ps = p["distanceCm"], p["lightEstimate"], p["postureScore"]
        ec, fs = p["eyesClosedSec"], p["fatigueScore"]
        hp = p.get("headPose")
        head_bad = hp in ("turn", "tilt")
        checks = [
            ("dist", d, d is not None and d < s.min_dist, d is not None and d >= s.min_dist + 3,
             s.persist_s, s.cooldown_s),
            ("light", lt if present else None, lt is not None and lt < s.min_light,
             lt is not None and lt >= s.min_light + 5, s.persist_s, s.cooldown_s),
            ("post", ps, ps is not None and ps < s.pos_min, ps is not None and ps >= s.pos_min + 5,
             s.persist_s, s.cooldown_s),
            ("head", hp, head_bad, hp is not None and not head_bad, max(20, s.persist_s), s.cooldown_s),
            ("sleep", ec, ec is not None and ec >= s.sleep_s, ec is not None and ec < 0.3, 0, 15),
            ("fatigue", fs, fs is not None and fs >= s.fat_max, fs is not None and fs < s.fat_max - 10,
             20, 300),
            # gesto tenso mantenido 2 minutos; como mucho un aviso cada 15 minutos
            ("mood", p.get("moodLabel"), p.get("moodLabel") == "tense",
             p.get("moodLabel") not in (None, "tense"), 120, 900),
        ]
        for key, value, bad, ok, persist, cooldown in checks:
            if self.check(key, value, bad, ok, now, persist, cooldown):
                raised.append(key)
        return raised


class Pomodoro:
    def __init__(self, work_min: int, break_min: int):
        self.work_s = work_min * 60
        self.break_s = break_min * 60
        self.phase = "work"
        self.left = self.work_s

    def tick(self) -> str | None:
        """Avanza un segundo. Devuelve 'break' o 'work' cuando cambia de fase."""
        self.left -= 1
        if self.left > 0:
            return None
        if self.phase == "work":
            self.phase, self.left = "break", self.break_s
            return "break"
        self.phase, self.left = "work", self.work_s
        return "work"
