// Código generado con IA a partir de desktop/fokus/rules.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import fokus.model.Settings;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Motor de reglas: avisa cuando un problema dura {@code persist} s, como mucho una vez cada {@code cooldown} s.
 *
 * <p>Un problema solo se da por resuelto al cruzar el umbral con margen (histéresis):
 * entre «mal» y «bien» el contador sigue donde estaba.
 */
public class RuleEngine {

    /** Estado de una regla. */
    public static class State {
        public Double since;
        public Double last;
        public double persist;
    }

    private final Map<String, State> state = new HashMap<String, State>();
    private final Map<String, Double> muted = new HashMap<String, Double>();
    /** «No molestar» hasta este instante: todo salvo el aviso de sueño. */
    public double dndUntil = 0.0;

    public State state(String key) {
        return state.get(key);
    }

    public void mute(String key, double until) {
        muted.put(key, until);
    }

    public boolean isMuted(String key, double now) {
        Double m = muted.get(key);
        return !"sleep".equals(key) && ((m != null && m > now) || dndUntil > now);
    }

    /**
     * Comprueba una regla. {@code value == null} significa «sin dato».
     *
     * @return true si hay que avisar ahora
     */
    public boolean check(String key, Object value, boolean bad, boolean ok, double now, double persist,
                         double cooldown) {
        State st = state.get(key);
        if (st == null) {
            st = new State();
            state.put(key, st);
        }
        st.persist = persist;
        if (value == null || isMuted(key, now)) {
            st.since = null;
            return false;
        }
        if (bad) {
            if (st.since == null) {
                st.since = now;
            }
            if (now - st.since >= persist && (st.last == null || now - st.last >= cooldown)) {
                st.last = now;
                return true;
            }
        } else if (ok) {
            st.since = null;
        }
        return false;
    }

    /** Segundos que lleva un problema sin haber avisado aún (para mostrar «Avisamos en 4 s»). */
    public Double watching(String key, double now) {
        State st = state.get(key);
        if (st == null || st.since == null) {
            return null;
        }
        if (st.last != null && st.last >= st.since) {
            return null;
        }
        return now - st.since;
    }

    /** Evalúa todas las reglas con la lectura ya procesada y devuelve los avisos que saltan. */
    public List<String> evaluate(Map<String, Object> p, Settings s, double now, boolean present) {
        List<String> raised = new ArrayList<String>();
        Double d = (Double) p.get("distanceCm");
        Double lt = p.get("lightEstimate") == null ? null : ((Number) p.get("lightEstimate")).doubleValue();
        Double ps = p.get("postureScore") == null ? null : ((Number) p.get("postureScore")).doubleValue();
        Double ec = (Double) p.get("eyesClosedSec");
        Double fs = p.get("fatigueScore") == null ? null : ((Number) p.get("fatigueScore")).doubleValue();
        String hp = (String) p.get("headPose");
        String mood = (String) p.get("moodLabel");
        boolean headBad = "turn".equals(hp) || "tilt".equals(hp);

        if (check("dist", d, d != null && d < s.minDist, d != null && d >= s.minDist + 3, now,
                s.persistS, s.cooldownS)) {
            raised.add("dist");
        }
        if (check("light", present ? lt : null, lt != null && lt < s.minLight, lt != null && lt >= s.minLight + 5,
                now, s.persistS, s.cooldownS)) {
            raised.add("light");
        }
        if (check("post", ps, ps != null && ps < s.posMin, ps != null && ps >= s.posMin + 5, now,
                s.persistS, s.cooldownS)) {
            raised.add("post");
        }
        if (check("head", hp, headBad, hp != null && !headBad, now, Math.max(20, s.persistS), s.cooldownS)) {
            raised.add("head");
        }
        if (check("sleep", ec, ec != null && ec >= s.sleepS, ec != null && ec < 0.3, now, 0, 15)) {
            raised.add("sleep");
        }
        if (check("fatigue", fs, fs != null && fs >= s.fatMax, fs != null && fs < s.fatMax - 10, now, 20, 300)) {
            raised.add("fatigue");
        }
        // gesto tenso mantenido 2 minutos; como mucho un aviso cada 15 minutos
        if (check("mood", mood, "tense".equals(mood), mood != null && !"tense".equals(mood), now, 120, 900)) {
            raised.add("mood");
        }
        return raised;
    }
}
