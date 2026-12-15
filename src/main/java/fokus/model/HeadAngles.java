// Código generado con IA a partir de desktop/fokus/face.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

/**
 * Orientación de la cabeza en grados respecto a la posición de referencia
 * (+ = hacia tu izquierda / hacia abajo / ladeada a tu izquierda) y respecto a la cámara.
 */
public class HeadAngles {
    public final double yaw;
    public final double pitch;
    public final double roll;
    public final double camYaw;
    public final double camPitch;

    public HeadAngles(double yaw, double pitch, double roll, double camYaw, double camPitch) {
        this.yaw = yaw;
        this.pitch = pitch;
        this.roll = roll;
        this.camYaw = camYaw;
        this.camPitch = camPitch;
    }
}
