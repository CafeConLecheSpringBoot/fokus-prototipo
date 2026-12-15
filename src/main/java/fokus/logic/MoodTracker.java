// Código generado con IA a partir de desktop/fokus/mood.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import fokus.model.MoodReading;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Aprende tu cara en reposo durante unos segundos y suaviza las emociones fotograma a fotograma. */
public class MoodTracker {
    /** Segundos para aprender tu cara en reposo. */
    public static final double CAL_S = 10;
    /** Fotogramas mínimos para la referencia. */
    static final int CAL_MIN = 30;
    /** Suavizado por fotograma (~10 fps → unos 1-2 s). */
    static final double ALPHA = 0.08;

    private Double t0;
    private List<Map<String, Double>> cal;
    private Map<String, Double> base;
    private Map<String, Double> ema;

    public MoodTracker() {
        reset();
    }

    public final void reset() {
        t0 = null;
        cal = new ArrayList<Map<String, Double>>();
        base = null;
        ema = null;
    }

    public void feed(Map<String, Double> blend, Double jaw, double now) {
        Map<String, Double> f = MoodLogic.features(blend);
        if (f == null || (jaw != null && jaw > 0.5)) {   // bostezo o boca muy abierta: no cuenta
            return;
        }
        if (base == null) {
            if (t0 == null) {
                t0 = now;
            }
            cal.add(f);
            if (now - t0 >= CAL_S && cal.size() >= CAL_MIN) {
                base = new LinkedHashMap<String, Double>();
                for (String k : MoodLogic.FEATURES) {
                    List<Double> xs = new ArrayList<Double>();
                    for (Map<String, Double> x : cal) {
                        xs.add(x.get(k));
                    }
                    base.put(k, FatigueTracker.median(xs));
                }
                cal = new ArrayList<Map<String, Double>>();
            }
            return;
        }
        // si ahora estás más relajado que en la referencia, la referencia baja poco a poco
        Map<String, Double> diff = new LinkedHashMap<String, Double>();
        for (String k : MoodLogic.FEATURES) {
            double b = base.get(k);
            if (f.get(k) < b) {
                b += (f.get(k) - b) * 0.01;
                base.put(k, b);
            }
            diff.put(k, Math.max(0.0, f.get(k) - b));
        }
        Map<String, Double> sc = MoodLogic.scores(diff);
        if (ema == null) {
            ema = sc;
        } else {
            Map<String, Double> next = new LinkedHashMap<String, Double>();
            for (Map.Entry<String, Double> e : sc.entrySet()) {
                next.put(e.getKey(), ema.get(e.getKey()) * (1 - ALPHA) + e.getValue() * ALPHA);
            }
            ema = next;
        }
    }

    public MoodReading reading(double now) {
        if (base == null) {
            double left = CAL_S - (t0 == null ? 0 : now - t0);
            return new MoodReading(Math.max(1, (int) (left + 0.999)), null);
        }
        return new MoodReading(0, ema == null ? null : new LinkedHashMap<String, Double>(ema));
    }
}
