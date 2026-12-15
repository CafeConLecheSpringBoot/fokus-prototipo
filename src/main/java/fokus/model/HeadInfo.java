// Código generado con IA a partir de desktop/fokus/face.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

/** Clasificación de la orientación de la cabeza: clave, si hay que avisar, texto corto y explicación. */
public class HeadInfo {
    /** "turn", "tilt", "down", "up" o "front". */
    public final String key;
    public final boolean bad;
    public final String label;
    public final String detail;

    public HeadInfo(String key, boolean bad, String label, String detail) {
        this.key = key;
        this.bad = bad;
        this.label = label;
        this.detail = detail;
    }
}
