// Código generado con IA a partir de desktop/fokus/model.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

import java.util.LinkedHashMap;
import java.util.Map;

/** Lo que entrega una fuente (cámara, demostración o sensores) en un instante. Null = sin dato. */
public class Reading {
    public final Double dist;
    public final Double light;
    public final Double post;
    public final boolean present;
    public final FatigueReading fatigue;
    public final Map<String, Object> flags;
    public final HeadAngles head;
    public final MoodReading mood;

    public Reading(Double dist, Double light, Double post, boolean present, FatigueReading fatigue,
                   Map<String, Object> flags, HeadAngles head, MoodReading mood) {
        this.dist = dist;
        this.light = light;
        this.post = post;
        this.present = present;
        this.fatigue = fatigue;
        this.flags = flags == null ? new LinkedHashMap<String, Object>() : flags;
        this.head = head;
        this.mood = mood;
    }

    /** Lectura de alguien que no está delante de la pantalla. */
    public static Reading away(Double light) {
        Map<String, Object> flags = new LinkedHashMap<String, Object>();
        flags.put("faceDetected", false);
        return new Reading(null, light, null, false, null, flags, null, null);
    }
}
