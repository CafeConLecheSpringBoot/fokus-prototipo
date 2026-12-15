// Código generado con IA a partir de desktop/fokus/mood.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Estado de ánimo aproximado a partir de la expresión de la cara (blendshapes de MediaPipe).
 * Lee gestos (sonrisa, ceño, labios apretados, comisuras, cejas) comparados con tu cara en reposo.
 */
public final class MoodLogic {
    public static final String[] FEATURES = {"smile", "frown", "bdown", "binner", "bouter", "press", "sneer", "wide"};
    /** Por debajo de esta intensidad, «Tranquilo». */
    public static final double MIN_SCORE = 0.35;

    private MoodLogic() {
    }

    private static double cl(double v) {
        return Math.max(0.0, Math.min(1.0, v));
    }

    private static double get(Map<String, Double> m, String k) {
        Double v = m.get(k);
        return v == null ? 0.0 : v;
    }

    private static double avg(Map<String, Double> b, String x, String y) {
        return (get(b, x) + get(b, y)) / 2;
    }

    /** Rasgos del gesto (0-1) a partir de los blendshapes, o null si no hay blendshapes. */
    public static Map<String, Double> features(Map<String, Double> blend) {
        if (blend == null || !blend.containsKey("mouthSmileLeft")) {
            return null;
        }
        Map<String, Double> f = new LinkedHashMap<String, Double>();
        f.put("smile", avg(blend, "mouthSmileLeft", "mouthSmileRight"));
        f.put("frown", avg(blend, "mouthFrownLeft", "mouthFrownRight"));
        f.put("bdown", avg(blend, "browDownLeft", "browDownRight"));
        f.put("binner", get(blend, "browInnerUp"));
        f.put("bouter", avg(blend, "browOuterUpLeft", "browOuterUpRight"));
        f.put("press", avg(blend, "mouthPressLeft", "mouthPressRight"));
        f.put("sneer", avg(blend, "noseSneerLeft", "noseSneerRight"));
        f.put("wide", avg(blend, "eyeWideLeft", "eyeWideRight"));
        return f;
    }

    /** Intensidad (0-1) de cada emoción a partir de los rasgos ya restada la cara en reposo. */
    public static Map<String, Double> scores(Map<String, Double> d) {
        double happy = cl(get(d, "smile") / 0.30);
        double tense = cl((get(d, "bdown") + 0.8 * get(d, "press") + get(d, "sneer")) / 0.40);
        double focus = cl(get(d, "bdown") / 0.15) * (1 - tense);
        double low = cl((get(d, "frown") + 0.6 * get(d, "binner")) / 0.25) * (1 - happy);
        double surprise = cl((get(d, "wide") + 0.6 * get(d, "binner") + 0.6 * get(d, "bouter")) / 0.40) * (1 - tense);
        Map<String, Double> sc = new LinkedHashMap<String, Double>();
        sc.put("happy", happy);
        sc.put("focus", focus);
        sc.put("tense", tense);
        sc.put("low", low);
        sc.put("surprise", surprise);
        return sc;
    }

    public static String topMood(Map<String, Double> sc) {
        String best = null;
        double bestV = -1;
        for (Map.Entry<String, Double> e : sc.entrySet()) {
            if (e.getValue() > bestV) {
                best = e.getKey();
                bestV = e.getValue();
            }
        }
        return best != null && bestV >= MIN_SCORE ? best : "calm";
    }

    /** Ánimo de 0 (bajo) a 100 (bueno); 50 es neutro. */
    public static int valence(Map<String, Double> sc) {
        double v = 50 + 45 * get(sc, "happy") - 30 * get(sc, "tense") - 40 * get(sc, "low")
                + 5 * get(sc, "surprise");
        return (int) Math.round(Math.max(0.0, Math.min(100.0, v)));
    }
}
