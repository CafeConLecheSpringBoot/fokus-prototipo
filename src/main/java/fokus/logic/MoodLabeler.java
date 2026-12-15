// Código generado con IA a partir de desktop/fokus/mood.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import java.util.Map;

/** Convierte las intensidades en una etiqueta estable: solo cambia si la nueva dura HOLD_TICKS lecturas. */
public class MoodLabeler {
    static final int HOLD_TICKS = 3;

    private String label;
    private String cand;
    private int n;

    public String update(Map<String, Double> sc) {
        String k = MoodLogic.topMood(sc);
        if (label == null || k.equals(label)) {
            label = k;
            cand = null;
            n = 0;
        } else if (k.equals(cand)) {
            n++;
            if (n >= HOLD_TICKS) {
                label = k;
                cand = null;
                n = 0;
            }
        } else {
            cand = k;
            n = 1;
        }
        return label;
    }
}
