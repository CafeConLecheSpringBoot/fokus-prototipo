// Código generado con IA a partir de desktop/fokus/session.py (v0.3.1). Revisar antes de entregar.
package fokus.session;

import fokus.logic.FaceMath;
import fokus.logic.FatigueScore;
import fokus.logic.MoodLabeler;
import fokus.logic.MoodLogic;
import fokus.logic.Pomodoro;
import fokus.logic.RuleEngine;
import fokus.model.AlertType;
import fokus.model.FatigueReading;
import fokus.model.HeadAngles;
import fokus.model.HeadInfo;
import fokus.model.Mood;
import fokus.model.MoodReading;
import fokus.model.Reading;
import fokus.model.Settings;
import fokus.storage.Store;
import fokus.util.Fmt;

import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Una sesión de trabajo: lectura → payload JSON → reglas → persistencia.
 * No depende de JavaFX: la interfaz llama a {@link #tick} una vez por segundo.
 */
public class Session {
    static final int MEASURE_EVERY_S = 5;
    static final int SAVE_EVERY_S = 10;

    public final Store store;
    public final Settings settings;
    public final String mode;
    public final LocalDateTime start;
    public final long id;
    public final Pomodoro pomo;
    public final RuleEngine rules = new RuleEngine();
    public final Map<String, Integer> counts = new LinkedHashMap<String, Integer>();
    /** Últimos avisos (tipo, hora), el más reciente primero. */
    public final List<Object[]> alerts = new ArrayList<Object[]>();
    /** Distancia de los últimos 3 minutos, para la gráfica. */
    /** Distancia de los últimos 180 s; null cuando no se te ve (LinkedList admite null, ArrayDeque no). */
    public final Deque<Double> series = new java.util.LinkedList<Double>();

    public int sec;
    public int presentS;
    public int awayS;
    public boolean paused;
    private int n;
    private int fav;
    private Double awaySince;
    private int streak;
    private Double fs;
    private final Map<String, Double> ema = new HashMap<String, Double>();
    private final Map<String, Double> agg = new HashMap<String, Double>();
    private final Map<String, Integer> moodS = new LinkedHashMap<String, Integer>();
    private final MoodLabeler moodLabel = new MoodLabeler();
    private Map<String, Double> moodSc;

    public Session(Store store, Settings settings, String mode, LocalDateTime start) {
        this.store = store;
        this.settings = settings;
        this.mode = mode;
        this.start = start;
        this.id = store.startSession(start, mode, false);
        this.pomo = new Pomodoro(settings.pomoMin, settings.breakMin);
        for (AlertType t : AlertType.values()) {
            counts.put(t.key, 0);
        }
        for (Mood m : Mood.values()) {
            moodS.put(m.key, 0);
        }
    }

    private double agg(String k) {
        Double v = agg.get(k);
        return v == null ? 0 : v;
    }

    private void add(String k, double v) {
        agg.put(k, agg(k) + v);
    }

    private Double avg(String k) {
        double cnt = agg(k + "n");
        return cnt > 0 ? Fmt.round1(agg(k) / cnt) : null;
    }

    public Map<String, Object> stats() {
        Map<String, Object> s = new LinkedHashMap<String, Object>();
        s.put("avg_dist", avg("d"));
        s.put("avg_light", avg("l"));
        s.put("avg_post", avg("p"));
        s.put("avg_fat", avg("f"));
        s.put("front_pct", agg("hn") > 0 ? (double) Math.round(agg("front") / agg("hn") * 100) : null);
        s.put("turned_s", (int) agg("turned"));
        s.put("avg_mood", avg("m"));
        s.put("top_mood", topMood());
        Map<String, Object> mix = new LinkedHashMap<String, Object>();
        for (Map.Entry<String, Integer> e : moodS.entrySet()) {
            if (e.getValue() > 0) {
                mix.put(e.getKey(), e.getValue());
            }
        }
        s.put("mood_mix", mix);
        return s;
    }

    public String topMood() {
        String best = null;
        int bestV = 0;
        for (Map.Entry<String, Integer> e : moodS.entrySet()) {
            if (e.getValue() > bestV) {
                best = e.getKey();
                bestV = e.getValue();
            }
        }
        return best;
    }

    public Double favPct() {
        return n > 0 ? (double) Math.round((double) fav / n * 100) : null;
    }

    public void save(LocalDateTime wall, boolean live) {
        if (sec >= 5) {
            store.updateSession(id, wall, sec, presentS, favPct(), stats(), live);
        }
    }

    private Double smooth(String key, Double v) {
        if (v == null) {
            ema.put(key, null);
            return null;
        }
        Double prev = ema.get(key);
        double next = prev == null ? v : prev * 0.6 + v * 0.4;
        ema.put(key, next);
        return next;
    }

    private static Double round(Double v) {
        return v == null ? null : (double) Math.round(v);
    }

    public TickResult tick(Reading r, double now, LocalDateTime wall) {
        Settings s = settings;
        sec += 1;
        List<String> raised = new ArrayList<String>();
        TickResult res = new TickResult();

        String ev = pomo.tick();
        if ("break".equals(ev)) {
            raised.add("brk");
        } else if ("work".equals(ev)) {
            res.breakOver = true;
        }

        if (r.present) {
            presentS += 1;
            streak += 1;
            if (awaySince != null && now - awaySince >= 60) {
                res.returnedAfter = now - awaySince;
            }
            awaySince = null;
        } else {
            awayS += 1;
            if (awaySince == null) {
                awaySince = now;
            }
        }
        res.away = awaySince != null && now - awaySince >= s.awayS;
        if (res.away) {
            streak = 0;
        }

        Double dist = smooth("d", r.dist);
        Double light = smooth("l", r.light);
        Double post = smooth("p", r.post);
        HeadAngles h = r.head;
        Double hy = smooth("hy", h == null ? null : h.yaw);
        Double hp = smooth("hp", h == null ? null : h.pitch);
        Double hr = smooth("hr", h == null ? null : h.roll);
        Double hcy = smooth("hcy", h == null ? null : h.camYaw);
        Double hcp = smooth("hcp", h == null ? null : h.camPitch);
        HeadInfo info = FaceMath.headInfo(hy, hp, hr, s.headMax);
        res.head = info;

        Map<String, Object> p = new LinkedHashMap<String, Object>();
        p.put("sessionId", id);
        p.put("capturedAt", wall.withNano(0).atZone(ZoneId.systemDefault())
                .format(DateTimeFormatter.ISO_OFFSET_DATE_TIME));
        p.put("sourceMode", mode);
        p.put("present", r.present);
        p.put("distanceCm", Fmt.round1(dist));
        p.put("lightEstimate", round(light));
        p.put("postureScore", round(post));
        p.put("headYawDeg", round(hy));
        p.put("headPitchDeg", round(hp));
        p.put("headRollDeg", round(hr));
        p.put("headToCameraDeg", hcy == null ? null
                : (double) Math.round(Math.sqrt(hcy * hcy + (hcp == null ? 0 : hcp * hcp))));
        p.put("headPose", info == null ? null : info.key);
        p.put("fatigueScore", null);
        p.put("eyesClosedSec", null);
        p.put("perclos", null);
        p.put("blinkRate", null);
        p.put("blinkMs", null);
        p.put("longBlinksMin", null);
        p.put("microsleeps5m", null);
        p.put("yawns5m", null);
        p.put("nods5m", null);
        p.put("moodLabel", null);
        p.put("moodValence", null);
        p.put("moodScores", null);
        Map<String, Object> flags = new LinkedHashMap<String, Object>(r.flags);
        p.put("qualityFlags", flags);

        FatigueReading f = r.fatigue;
        if (f != null && f.calibLeft == 0) {
            FatigueScore sc = FatigueScore.of(f, streak / 60.0);
            res.why = sc.why;
            fs = fs == null ? sc.score : fs * 0.9 + sc.score * 0.1;
            p.put("fatigueScore", (double) Math.round(fs));
            p.put("eyesClosedSec", Fmt.round1(f.closedFor));
            p.put("perclos", (double) Math.round(f.perclos));
            p.put("blinkRate", (double) Math.round(f.blinkRate));
            p.put("blinkMs", (double) Math.round(f.blinkMs));
            p.put("longBlinksMin", Fmt.round1(f.longBlinks));
            p.put("microsleeps5m", f.micro);
            p.put("yawns5m", f.yawns);
            p.put("nods5m", f.nods);
            flags.put("eyeDataValid", Math.round(f.valid * 100) / 100.0);
        }
        MoodReading m = r.present ? r.mood : null;
        if (m != null && m.calibLeft > 0) {
            res.moodCalib = m.calibLeft;
        } else if (m != null && !m.scores.isEmpty()) {
            if (moodSc == null) {
                moodSc = new LinkedHashMap<String, Double>(m.scores);
            } else {
                Map<String, Double> next = new LinkedHashMap<String, Double>();
                for (Map.Entry<String, Double> e : m.scores.entrySet()) {
                    next.put(e.getKey(), moodSc.get(e.getKey()) * 0.5 + e.getValue() * 0.5);
                }
                moodSc = next;
            }
            String lab = moodLabel.update(moodSc);
            p.put("moodLabel", lab);
            p.put("moodValence", MoodLogic.valence(moodSc));
            Map<String, Object> scores = new LinkedHashMap<String, Object>();
            for (Map.Entry<String, Double> e : moodSc.entrySet()) {
                scores.put(e.getKey(), Math.round(e.getValue() * 100) / 100.0);
            }
            p.put("moodScores", scores);
        }
        res.payload = p;

        raised.addAll(rules.evaluate(p, s, now, r.present));
        series.addLast((Double) p.get("distanceCm"));
        while (series.size() > 180) {
            series.removeFirst();
        }
        Double ps = (Double) p.get("postureScore");
        if (ps != null) {
            n += 1;
            if (ps >= s.posMin) {
                fav += 1;
            }
        }
        accumulate("d", (Double) p.get("distanceCm"), true);
        accumulate("l", (Double) p.get("lightEstimate"), r.present);
        accumulate("p", ps, true);
        accumulate("f", (Double) p.get("fatigueScore"), true);
        Object val = p.get("moodValence");
        accumulate("m", val == null ? null : ((Number) val).doubleValue(), true);
        if (info != null) {
            add("hn", 1);
            if ("front".equals(info.key) || "down".equals(info.key)) {
                add("front", 1);
            }
            if (info.bad) {
                add("turned", 1);
            }
        }
        String lab = (String) p.get("moodLabel");
        if (lab != null) {
            moodS.put(lab, moodS.get(lab) + 1);
        }

        Long mid = null;
        if (!raised.isEmpty() || sec % MEASURE_EVERY_S == 0) {
            mid = store.addMeasurement(id, wall, p);
        }
        for (String k : raised) {
            counts.put(k, counts.get(k) + 1);
            alerts.add(0, new Object[] {k, wall});
            store.addAlert(id, k, wall, mid);
        }
        while (alerts.size() > 20) {
            alerts.remove(alerts.size() - 1);
        }
        if (!raised.isEmpty() || sec % SAVE_EVERY_S == 0) {
            save(wall, true);
        }
        res.raised = raised;
        return res;
    }

    private void accumulate(String key, Double v, boolean cond) {
        if (v != null && cond) {
            add(key, v);
            add(key + "n", 1);
        }
    }

    /** Termina la sesión. Las de menos de 5 s no se guardan. Devuelve si se guardó. */
    public boolean end(LocalDateTime wall) {
        if (sec < 5) {
            store.discardSession(id);
            return false;
        }
        save(wall, false);
        return true;
    }

    public int alertTotal() {
        int t = 0;
        for (int v : counts.values()) {
            t += v;
        }
        return t;
    }
}
