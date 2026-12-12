import random
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from fokus.face import analyze, distance_cm, posture_score
from fokus.fatigue import EyeSample, FatigueTracker, fatigue_level, fatigue_score
from fokus.model import FatigueReading, Reading, Settings
from fokus.rules import Pomodoro, RuleEngine
from fokus.session import Session
from fokus.sources import SimSource
from fokus.storage import Store

T0 = datetime(2026, 12, 10, 10, 0, 0)


# ---------- reglas ----------

def test_rule_waits_for_persistence_then_respects_cooldown():
    r = RuleEngine()
    fired = [t for t in range(0, 200) if r.check("x", 1, True, False, t, 10, 60)]
    assert fired == [10, 70, 130, 190]


def test_rule_hysteresis_keeps_counting_between_thresholds():
    r = RuleEngine()
    r.check("x", 1, True, False, 0, 10, 60)            # empieza mal
    r.check("x", 1, False, False, 5, 10, 60)           # zona intermedia: no resetea
    assert r.check("x", 1, True, False, 10, 10, 60)    # 10 s desde el inicio → avisa


def test_rule_resets_when_clearly_ok_and_on_missing_value():
    r = RuleEngine()
    r.check("x", 1, True, False, 0, 10, 60)
    r.check("x", 1, False, True, 5, 10, 60)
    assert not r.check("x", 1, True, False, 10, 10, 60)
    r.check("y", 1, True, False, 0, 10, 60)
    r.check("y", None, False, False, 5, 10, 60)
    assert not r.check("y", 1, True, False, 10, 10, 60)


def test_watching_reports_progress_until_alert():
    r = RuleEngine()
    r.check("x", 1, True, False, 0, 10, 60)
    assert r.watching("x", 4) == 4
    r.check("x", 1, True, False, 10, 10, 60)
    assert r.watching("x", 11) is None


def test_pomodoro_cycles():
    p = Pomodoro(1, 1)
    events = [e for e in (p.tick() for _ in range(120)) if e]
    assert events == ["break", "work"]


# ---------- cansancio ----------

def _feed(tr, t, seconds, lid=0.1, jaw=0.0, pitch=0.0, fps=10):
    for i in range(int(seconds * fps)):
        tr.feed(EyeSample(lid=lid, ear=0.3, jaw=jaw, pitch=pitch, yaw=0.0), t + i / fps)
    return t + seconds


def test_fatigue_needs_baseline_first():
    tr = FatigueTracker(cal_s=5)
    _feed(tr, 0, 2)
    assert tr.reading(2).calib_left == 3


def test_blinks_and_long_blinks_are_counted():
    tr = FatigueTracker(cal_s=2)
    t = _feed(tr, 0, 3)
    for _ in range(6):
        t = _feed(tr, t, 0.2, lid=0.95)   # parpadeo normal
        t = _feed(tr, t, 2)
    t = _feed(tr, t, 0.5, lid=0.95)       # parpadeo lento / microsueño
    t = _feed(tr, t, 1)
    f = tr.reading(t)
    assert f.blink_rate > 0
    assert f.long_blinks > 0
    assert f.micro == 1


def test_looking_down_does_not_count_as_closed_eyes():
    tr = FatigueTracker(cal_s=2)
    t = _feed(tr, 0, 3)
    t = _feed(tr, t, 10, lid=0.9, pitch=25)   # mirando al teclado: párpados bajos
    f = tr.reading(t)
    assert f.closed_for == 0
    assert f.perclos == 0
    assert f.valid < 0.5


def test_continuous_closure_reports_closed_for():
    tr = FatigueTracker(cal_s=2)
    t = _feed(tr, 0, 3)
    t = _feed(tr, t, 3, lid=0.95)
    assert tr.reading(t).closed_for >= 2.5


def test_yawn_and_nod():
    tr = FatigueTracker(cal_s=2)
    t = _feed(tr, 0, 3)
    t = _feed(tr, t, 2, jaw=0.8)                  # bostezo
    t = _feed(tr, t, 0.5, lid=0.95)               # ojos cerrados...
    t = _feed(tr, t, 1, lid=0.95, pitch=20)       # ...y cae la cabeza
    t = _feed(tr, t, 1)                           # vuelve
    f = tr.reading(t)
    assert f.yawns == 1
    assert f.nods == 1


def test_fatigue_score_levels():
    calm, why = fatigue_score(FatigueReading(perclos=3, blink_rate=15, blink_ms=150), 10)
    assert calm < 5 and why == []
    tired, why = fatigue_score(FatigueReading(perclos=25, long_blinks=6, blink_ms=420, yawns=3, micro=2, nods=1), 120)
    assert tired == pytest.approx(100)
    assert len(why) == 2
    assert fatigue_level(10) == "Atento" and fatigue_level(80) == "Muy cansado"


# ---------- cara ----------

def _landmarks(ipd_px=100, w=640, h=480):
    pts = [SimpleNamespace(x=0.5, y=0.5) for _ in range(478)]
    cx, cy = 0.5, 0.45
    pts[468] = SimpleNamespace(x=cx - ipd_px / 2 / w, y=cy)
    pts[473] = SimpleNamespace(x=cx + ipd_px / 2 / w, y=cy)
    pts[1] = SimpleNamespace(x=cx, y=cy + 0.08)
    pts[10] = SimpleNamespace(x=cx, y=cy - 0.15)
    pts[152] = SimpleNamespace(x=cx, y=cy + 0.25)
    for a, b in ((33, 133), (263, 362), (61, 291)):
        pts[a] = SimpleNamespace(x=cx - 0.05, y=cy)
        pts[b] = SimpleNamespace(x=cx + 0.05, y=cy)
    for a, b in ((159, 145), (386, 374)):
        pts[a] = SimpleNamespace(x=cx, y=cy - 0.01)
        pts[b] = SimpleNamespace(x=cx, y=cy + 0.01)
    pts[13] = SimpleNamespace(x=cx, y=cy + 0.15)
    pts[14] = SimpleNamespace(x=cx, y=cy + 0.16)
    return pts


def test_distance_scales_inversely_with_pupil_distance():
    cal = {"distance_cm": 60, "ipd_px": 100}
    assert distance_cm(100, 640, cal) == pytest.approx(60)
    assert distance_cm(150, 640, cal) == pytest.approx(40)
    assert distance_cm(100, 640, None) == pytest.approx(0.75 * 640 * 6.3 / 100)   # óptica típica


def test_analyze_and_posture():
    g = analyze(_landmarks(), 640, 480, {"eyeBlinkLeft": 0.1, "eyeBlinkRight": 0.3, "jawOpen": 0.2})
    assert g["ipd"] == pytest.approx(100)
    assert g["lid"] == pytest.approx(0.2) and g["jaw"] == 0.2
    assert posture_score(g, g) == 100
    closer = analyze(_landmarks(ipd_px=130), 640, 480)
    assert posture_score(closer, g) < 100


# ---------- sesión y almacenamiento ----------

def test_session_raises_stores_and_ends():
    store = Store()
    s = Settings(persist_s=3)
    sess = Session(store, s, "SIMULATED", T0)
    sim = SimSource(rng=random.Random(1))
    sim.d = 40   # muy cerca
    raised = []
    for i in range(10):
        r = sess.tick(sim.read(i), i, T0 + timedelta(seconds=i))
        raised += r.raised
    assert "dist" in raised
    assert r.payload["sourceMode"] == "SIMULATED"
    assert r.payload["fatigueScore"] is not None
    summary = sess.end(T0 + timedelta(seconds=10))
    assert summary["saved"]
    [row] = store.sessions_since(T0 - timedelta(days=1))
    assert row["counts"]["dist"] >= 1 and row["duration_s"] == 10


def test_session_tracks_absence():
    store = Store()
    sess = Session(store, Settings(away_s=5), "SIMULATED", T0)
    away = Reading(None, 50, None, False, None, {})
    res = [sess.tick(away, i, T0) for i in range(6)]
    assert not res[3].away and res[5].away
    assert sess.away_s == 6 and sess.present_s == 0


def test_short_session_is_discarded():
    store = Store()
    sess = Session(store, Settings(), "SIMULATED", T0)
    assert sess.end(T0) == {"saved": False}
    assert store.sessions_since(T0 - timedelta(days=1)) == []


def test_settings_roundtrip_and_samples():
    store = Store()
    store.save_settings(Settings(min_dist=55, source="cam"))
    assert store.load_settings().min_dist == 55
    store.seed_samples_if_empty(T0)
    assert len(store.sessions_since(T0 - timedelta(days=7))) == 6
    store.delete_samples()
    assert not store.has_samples()


# ---------- cabeza ----------

def _turned(g, d_off, d_yaw):
    return {**g, "off": g["off"] + d_off, "yaw": g["yaw"] + d_yaw, "has_matrix": True}


def test_head_pose_sign_comes_from_landmarks_and_size_from_matrix():
    from fokus.face import head_pose
    base = {**analyze(_landmarks(), 640, 480), "has_matrix": True, "yaw": 0.0, "pitch": 0.0}
    left = head_pose(_turned(base, 0.3, -30), base)        # la matriz da el tamaño, la nariz el sentido
    right = head_pose(_turned(base, -0.3, 30), base)
    assert left["yaw"] == pytest.approx(30) and right["yaw"] == pytest.approx(-30)
    assert head_pose(base, base)["yaw"] == pytest.approx(0)
    # sin matriz se estima con los landmarks
    nomat = {**base, "has_matrix": False}
    assert head_pose({**nomat, "off": nomat["off"] + 0.45}, nomat)["yaw"] == pytest.approx(30, abs=0.5)


def test_head_info_classifies_orientation():
    from fokus.face import head_info
    assert head_info(None, 0, 0) is None
    assert head_info(2, 3, 1)[0] == "front"
    k, bad, label, _ = head_info(32, 0, 0)
    assert (k, bad, label) == ("turn", True, "Girada a la izquierda")
    assert head_info(-32, 0, 0)[2] == "Girada a la derecha"
    assert head_info(0, 0, 18)[:2] == ("tilt", True)
    assert head_info(0, 25, 0)[:2] == ("down", False)       # mirar el teclado no es un problema
    assert head_info(20, 0, 0, head_max=15)[0] == "turn"


def test_session_warns_when_head_stays_turned_and_reports_angles():
    store = Store()
    sess = Session(store, Settings(persist_s=3), "SIMULATED", T0)
    sim = SimSource(rng=random.Random(2))
    sim.yaw = 35
    raised = []
    for i in range(25):
        r = sess.tick(sim.read(i), i, T0 + timedelta(seconds=i))
        raised += r.raised
    assert "head" in raised                     # espera al menos 20 s aunque persist sea menor
    assert r.payload["headPose"] == "turn" and r.payload["headYawDeg"] > 25
    assert r.payload["headToCameraDeg"] is not None
    assert sess.stats()["front_pct"] < 50


# ---------- silenciar avisos ----------

def test_mute_and_do_not_disturb_never_silence_sleep():
    r = RuleEngine()
    r.mute("dist", 100)
    assert not any(r.check("dist", 1, True, False, t, 0, 0) for t in range(50))
    assert r.check("dist", 1, True, False, 150, 0, 0)
    r.dnd_until = 300
    assert not r.check("post", 1, True, False, 200, 0, 0)
    assert r.check("sleep", 1, True, False, 200, 0, 0)


# ---------- guardado continuo ----------

def test_running_session_is_saved_and_visible_in_stats():
    store = Store()
    sess = Session(store, Settings(), "SIMULATED", T0)
    sim = SimSource(rng=random.Random(3))
    for i in range(12):
        sess.tick(sim.read(i), i, T0 + timedelta(seconds=i))
    [row] = store.sessions_since(T0 - timedelta(days=1))     # sin haber pulsado «Terminar»
    assert row["live"] and row["duration_s"] == 10 and row["avg_dist"] is not None
    info, mins = store.last_session_minutes()
    assert info["live"] and mins and mins[0]["h"] is not None
    store.close_open_sessions()                              # simulamos un cierre inesperado
    [row] = store.sessions_since(T0 - timedelta(days=1))
    assert not row["live"] and row["duration_s"] == 10


def test_v01_database_is_migrated(tmp_path):
    import sqlite3
    path = tmp_path / "old.db"
    db = sqlite3.connect(path)
    db.executescript("""CREATE TABLE session (id INTEGER PRIMARY KEY, start_at TEXT NOT NULL, end_at TEXT,
        source_mode TEXT NOT NULL, alert_count INTEGER NOT NULL DEFAULT 0, duration_s INTEGER, present_s INTEGER,
        posture_fav REAL, sample INTEGER NOT NULL DEFAULT 0);
        INSERT INTO session (start_at, end_at, source_mode, duration_s) VALUES
        ('2026-12-09T10:00:00', '2026-12-09T11:00:00', 'WEBCAM', 3600);""")
    db.commit()
    db.close()
    store = Store(path)
    [row] = store.sessions_since(datetime(2026, 12, 1))
    assert row["duration_s"] == 3600 and row["front_pct"] is None
    n = store.export_csv(tmp_path / "out.csv")
    assert n == 1 and "cabeza_frente_pct" in (tmp_path / "out.csv").read_text(encoding="utf-8-sig")


# ---------- estado de ánimo ----------

from fokus.mood import MOODS, MoodLabeler, MoodTracker, scores, top_mood, valence  # noqa: E402

NEUTRAL = {"mouthSmileLeft": 0.05, "mouthSmileRight": 0.05, "mouthFrownLeft": 0.02, "mouthFrownRight": 0.02,
           "browDownLeft": 0.05, "browDownRight": 0.05, "browInnerUp": 0.08, "browOuterUpLeft": 0.03,
           "browOuterUpRight": 0.03, "mouthPressLeft": 0.05, "mouthPressRight": 0.05, "noseSneerLeft": 0.0,
           "noseSneerRight": 0.0, "eyeWideLeft": 0.03, "eyeWideRight": 0.03}


def _face(**kw):
    b = dict(NEUTRAL)
    b.update(kw)
    return b


def _mood_feed(tr, t, seconds, blend, jaw=0.05, fps=10):
    for i in range(int(seconds * fps)):
        tr.feed(blend, jaw, t + i / fps)
    return t + seconds


def test_mood_needs_neutral_reference_then_reads_expressions():
    tr = MoodTracker()
    t = _mood_feed(tr, 0, 3, NEUTRAL)
    assert tr.reading(t).calib_left > 0
    t = _mood_feed(tr, t, 8, NEUTRAL)
    assert top_mood(tr.reading(t).scores) == "calm"
    t = _mood_feed(tr, t, 4, _face(mouthSmileLeft=0.6, mouthSmileRight=0.6))
    assert top_mood(tr.reading(t).scores) == "happy"
    t = _mood_feed(tr, t, 4, _face(browDownLeft=0.45, browDownRight=0.45, mouthPressLeft=0.35, mouthPressRight=0.35))
    assert top_mood(tr.reading(t).scores) == "tense"


def test_mood_reference_is_personal():
    tr = MoodTracker()
    resting = _face(mouthFrownLeft=0.3, mouthFrownRight=0.3)   # alguien con las comisuras bajas en reposo
    t = _mood_feed(tr, 0, 12, resting)
    t = _mood_feed(tr, t, 4, resting)
    assert top_mood(tr.reading(t).scores) == "calm"


def test_mood_ignores_yawns():
    tr = MoodTracker()
    t = _mood_feed(tr, 0, 12, NEUTRAL)
    t = _mood_feed(tr, t, 4, _face(eyeWideLeft=0.6, eyeWideRight=0.6, browInnerUp=0.5), jaw=0.8)
    assert top_mood(tr.reading(t).scores) == "calm"


def test_mood_scores_and_valence():
    z = dict.fromkeys(("smile", "frown", "bdown", "binner", "bouter", "press", "sneer", "wide"), 0.0)
    assert top_mood(scores({**z, "bdown": 0.15})) == "focus"
    assert top_mood(scores({**z, "frown": 0.25, "binner": 0.1})) == "low"
    assert top_mood(scores({**z, "wide": 0.3, "binner": 0.2, "bouter": 0.2})) == "surprise"
    assert valence(scores({**z, "smile": 0.4})) > 80 > 50 == valence(scores(z)) > valence(scores({**z, "frown": .3}))


def test_mood_label_needs_a_few_seconds_to_change():
    lab = MoodLabeler()
    calm, happy = {"happy": 0.1}, {"happy": 0.9}
    assert lab.update(calm) == "calm"
    assert [lab.update(happy) for _ in range(3)] == ["calm", "calm", "happy"]
    assert lab.update(calm) == "happy"           # un instante no basta para volver


def test_session_reports_mood_saves_mix_and_warns_when_tense():
    store = Store()
    sess = Session(store, Settings(), "SIMULATED", T0)
    sim = SimSource(rng=random.Random(4))
    sim.mood = "happy"
    for i in range(20):
        r = sess.tick(sim.read(i), i, T0 + timedelta(seconds=i))
    assert r.payload["moodLabel"] == "happy" and r.payload["moodValence"] > 60
    sim.mood = "tense"
    raised = []
    for i in range(20, 160):
        r = sess.tick(sim.read(i), i, T0 + timedelta(seconds=i))
        raised += r.raised
    assert r.payload["moodLabel"] == "tense" and raised.count("mood") == 1
    sess.end(T0 + timedelta(seconds=160))
    [row] = store.sessions_since(T0 - timedelta(days=1))
    assert row["top_mood"] == "tense" and row["mood_mix"]["happy"] >= 15 and row["avg_mood"] is not None
    info, mins = store.last_session_minutes()
    assert any(m["a"] is not None for m in mins)
    assert set(row["mood_mix"]) <= set(MOODS)


def test_sensors_have_no_mood():
    r = SimSource(esp=True, rng=random.Random(5)).read(0)
    assert r.mood is None


# ---- luz ----
from fokus.light import estimate as light_estimate


def test_luz_habitacion_bien_iluminada_cuenta_como_buena():
    # con exposición automática una habitación con mucha luz da ~45 de brillo medio
    lv, back = light_estimate(45)
    assert lv >= 90 and not back


def test_luz_habitacion_oscura_avisa():
    lv, _ = light_estimate(15)
    assert lv < 35


def test_luz_contraluz_detectado():
    lv, back = light_estimate(60, 25)
    assert back and lv <= 30


def test_luz_cara_bien_iluminada_sin_contraluz():
    lv, back = light_estimate(45, 50)
    assert not back and lv >= 90
