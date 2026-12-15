// Código generado con IA a partir de desktop/fokus/mood.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

import java.util.LinkedHashMap;
import java.util.Map;

/** Intensidad de cada emoción (0-1), o los segundos que faltan para tener la cara de referencia. */
public class MoodReading {
    public final int calibLeft;
    public final Map<String, Double> scores;

    public MoodReading(int calibLeft, Map<String, Double> scores) {
        this.calibLeft = calibLeft;
        this.scores = scores == null ? new LinkedHashMap<String, Double>() : scores;
    }
}
