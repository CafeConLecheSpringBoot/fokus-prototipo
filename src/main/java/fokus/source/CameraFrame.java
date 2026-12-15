// Código generado con IA. Revisar antes de entregar.
package fokus.source;

import fokus.util.Json;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Un fotograma ya analizado por MediaPipe, tal y como lo envía camara/fokus_camara.py:
 * una línea JSON por fotograma con los landmarks que hacen falta, los blendshapes y el brillo.
 * El vídeo no sale del proceso de Python: solo números y, si se pide, una miniatura para la vista previa.
 */
public class CameraFrame {
    public int w;
    public int h;
    /** Brillo medio de la imagen 0-100. */
    public double lum;
    /** Brillo medio de la zona de la cara 0-100, o null si no hay cara. */
    public Double faceLum;
    public boolean face;
    public Map<Integer, double[]> landmarks = new HashMap<Integer, double[]>();
    public Map<String, Double> blend;
    /** Fila 2 de la matriz de transformación facial, o null. */
    public double[] matrix;
    /** Miniatura JPEG en base64 para la vista previa, o null. */
    public String jpeg;

    /** Tipo de mensaje: "frame", "status" o "error". */
    public String type;
    public String msg;

    @SuppressWarnings("unchecked")
    public static CameraFrame parse(String line) {
        Map<String, Object> o = Json.parseObject(line);
        CameraFrame f = new CameraFrame();
        f.type = String.valueOf(o.get("type"));
        if (!"frame".equals(f.type)) {
            f.msg = o.get("msg") == null ? "" : String.valueOf(o.get("msg"));
            return f;
        }
        f.w = ((Number) o.get("w")).intValue();
        f.h = ((Number) o.get("h")).intValue();
        f.lum = ((Number) o.get("lum")).doubleValue();
        f.face = Boolean.TRUE.equals(o.get("face"));
        f.faceLum = o.get("faceLum") instanceof Number ? ((Number) o.get("faceLum")).doubleValue() : null;
        Object lm = o.get("lm");
        if (lm instanceof Map) {
            for (Map.Entry<String, Object> e : ((Map<String, Object>) lm).entrySet()) {
                List<Object> xy = (List<Object>) e.getValue();
                f.landmarks.put(Integer.valueOf(e.getKey()),
                        new double[] {((Number) xy.get(0)).doubleValue(), ((Number) xy.get(1)).doubleValue()});
            }
        }
        Object b = o.get("blend");
        if (b instanceof Map) {
            f.blend = new HashMap<String, Double>();
            for (Map.Entry<String, Object> e : ((Map<String, Object>) b).entrySet()) {
                f.blend.put(e.getKey(), ((Number) e.getValue()).doubleValue());
            }
        }
        Object m = o.get("m");
        if (m instanceof List && ((List<Object>) m).size() == 3) {
            List<Object> ml = (List<Object>) m;
            f.matrix = new double[] {((Number) ml.get(0)).doubleValue(), ((Number) ml.get(1)).doubleValue(),
                ((Number) ml.get(2)).doubleValue()};
        }
        f.jpeg = o.get("jpg") instanceof String ? (String) o.get("jpg") : null;
        return f;
    }
}
