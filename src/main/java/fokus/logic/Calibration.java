// Código generado con IA a partir de desktop/fokus/camera.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import java.util.LinkedHashMap;
import java.util.Map;

/** Distancia medida con la cinta, distancia entre pupilas en ese momento y postura de referencia. */
public class Calibration {
    public double distanceCm;
    public double ipdPx;
    public FaceGeometry base;
    public String updatedAt;

    public Calibration(double distanceCm, double ipdPx, FaceGeometry base, String updatedAt) {
        this.distanceCm = distanceCm;
        this.ipdPx = ipdPx;
        this.base = base;
        this.updatedAt = updatedAt;
    }

    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<String, Object>();
        m.put("distance_cm", distanceCm);
        m.put("ipd_px", ipdPx);
        m.put("base", base == null ? null : base.toMap());
        m.put("updated_at", updatedAt);
        return m;
    }

    @SuppressWarnings("unchecked")
    public static Calibration fromMap(Map<String, Object> m) {
        if (m == null || !(m.get("ipd_px") instanceof Number)) {
            return null;
        }
        Object b = m.get("base");
        // las calibraciones de la v0.1 no tienen la referencia de la cabeza: se toma al ver la cara
        FaceGeometry base = b instanceof Map && ((Map<String, Object>) b).containsKey("off")
                ? FaceGeometry.fromMap((Map<String, Object>) b) : null;
        return new Calibration(((Number) m.get("distance_cm")).doubleValue(),
                ((Number) m.get("ipd_px")).doubleValue(), base,
                m.get("updated_at") == null ? null : String.valueOf(m.get("updated_at")));
    }
}
