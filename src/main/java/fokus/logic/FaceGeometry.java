// Código generado con IA a partir de desktop/fokus/face.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Geometría de la cara en un fotograma, calculada a partir de los landmarks de MediaPipe
 * que envía el proceso de la cámara (camara/fokus_camara.py).
 */
public class FaceGeometry {
    /** Distancia entre pupilas en píxeles. */
    public double ipd;
    /** Altura de los ojos en la imagen (0 arriba, 1 abajo). */
    public double ypos;
    /** (nariz - ojos) / alto de la cara: crece al bajar la cabeza. */
    public double pitchRatio;
    /** Ladeo de la cabeza en grados. */
    public double roll;
    /** Desplazamiento horizontal de la nariz respecto al centro de la cara: + = giro hacia tu izquierda. */
    public double off;
    /** Eye aspect ratio medio de los dos ojos. */
    public double ear;
    /** Cierre de párpados según MediaPipe (0 abierto, 1 cerrado) o null si no hay blendshapes. */
    public Double lid;
    /** Apertura de la boca 0..1. */
    public double jaw;
    public double pitch;
    public double yaw;
    public boolean hasMatrix;

    public static final int[] LANDMARKS = {1, 10, 13, 14, 33, 61, 133, 145, 152, 159, 234, 263, 291, 362, 374, 386,
        454, 468, 473};

    /**
     * Calcula la geometría.
     *
     * @param lm     landmarks normalizados (0-1), por índice de MediaPipe
     * @param w      ancho del fotograma en píxeles
     * @param h      alto del fotograma en píxeles
     * @param blend  blendshapes de MediaPipe (puede ser null)
     * @param matrix fila 2 de la matriz de transformación facial {m20, m21, m22} (puede ser null)
     */
    public static FaceGeometry analyze(Map<Integer, double[]> lm, int w, int h, Map<String, Double> blend,
                                       double[] matrix) {
        FaceGeometry g = new FaceGeometry();
        double[] a = p(lm, 468, w, h);
        double[] b = p(lm, 473, w, h);
        double[] nose = p(lm, 1, w, h);
        double[] lc = p(lm, 234, w, h);
        double[] rc = p(lm, 454, w, h);
        double halfW = Math.max(1.0, Math.abs(rc[0] - lc[0]) / 2);
        g.off = (nose[0] - (lc[0] + rc[0]) / 2) / halfW;
        g.ipd = nonZero(Math.hypot(a[0] - b[0], a[1] - b[1]));
        double eyeY = (a[1] + b[1]) / 2;
        double faceH = d(lm, 10, 152, w, h);
        double roll = Math.toDegrees(Math.atan2(b[1] - a[1], b[0] - a[0]));
        if (roll > 90) {
            roll -= 180;
        } else if (roll < -90) {
            roll += 180;
        }
        g.roll = roll;
        g.ear = (d(lm, 159, 145, w, h) / d(lm, 33, 133, w, h) + d(lm, 386, 374, w, h) / d(lm, 263, 362, w, h)) / 2;

        g.lid = null;
        Double jaw = null;
        if (blend != null && blend.containsKey("eyeBlinkLeft") && blend.containsKey("eyeBlinkRight")) {
            g.lid = (blend.get("eyeBlinkLeft") + blend.get("eyeBlinkRight")) / 2;
        }
        if (blend != null && blend.containsKey("jawOpen")) {
            jaw = blend.get("jawOpen");
        }
        if (jaw == null) {
            jaw = Math.min(1.0, d(lm, 13, 14, w, h) / d(lm, 61, 291, w, h) / 0.9);
        }
        g.jaw = jaw;

        g.ypos = eyeY / h;
        g.pitchRatio = (nose[1] - eyeY) / faceH;
        if (matrix != null) {
            g.pitch = Math.toDegrees(Math.atan2(matrix[1], matrix[2]));
            g.yaw = Math.toDegrees(Math.asin(clamp(-matrix[0], -1, 1)));
            g.hasMatrix = true;
        } else {
            g.pitch = g.pitchRatio * 200;
            g.yaw = 0.0;
            g.hasMatrix = false;
        }
        return g;
    }

    private static double[] p(Map<Integer, double[]> lm, int i, int w, int h) {
        double[] v = lm.get(i);
        if (v == null) {
            throw new IllegalArgumentException("Falta el landmark " + i);
        }
        return new double[] {v[0] * w, v[1] * h};
    }

    private static double d(Map<Integer, double[]> lm, int i, int j, int w, int h) {
        double[] a = p(lm, i, w, h);
        double[] b = p(lm, j, w, h);
        return nonZero(Math.hypot(a[0] - b[0], a[1] - b[1]));
    }

    private static double nonZero(double v) {
        return v == 0 ? 1e-6 : v;
    }

    static double clamp(double v, double lo, double hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    public FaceGeometry copy() {
        return fromMap(toMap());
    }

    /** Para guardar la posición de referencia con la calibración. */
    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<String, Object>();
        m.put("ipd", ipd);
        m.put("ypos", ypos);
        m.put("pitch_ratio", pitchRatio);
        m.put("roll", roll);
        m.put("off", off);
        m.put("ear", ear);
        m.put("lid", lid);
        m.put("jaw", jaw);
        m.put("pitch", pitch);
        m.put("yaw", yaw);
        m.put("has_matrix", hasMatrix);
        return m;
    }

    public static FaceGeometry fromMap(Map<String, Object> m) {
        FaceGeometry g = new FaceGeometry();
        g.ipd = num(m.get("ipd"));
        g.ypos = num(m.get("ypos"));
        g.pitchRatio = num(m.get("pitch_ratio"));
        g.roll = num(m.get("roll"));
        g.off = num(m.get("off"));
        g.ear = num(m.get("ear"));
        g.lid = m.get("lid") instanceof Number ? ((Number) m.get("lid")).doubleValue() : null;
        g.jaw = num(m.get("jaw"));
        g.pitch = num(m.get("pitch"));
        g.yaw = num(m.get("yaw"));
        g.hasMatrix = Boolean.TRUE.equals(m.get("has_matrix"));
        return g;
    }

    private static double num(Object o) {
        return o instanceof Number ? ((Number) o).doubleValue() : 0.0;
    }
}
