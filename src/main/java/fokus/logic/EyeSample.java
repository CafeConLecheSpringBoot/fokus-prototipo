// Código generado con IA a partir de desktop/fokus/fatigue.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

/** Datos de ojos, boca y cabeza de un fotograma, para el detector de cansancio. */
public class EyeSample {
    /** Media de eyeBlinkLeft/Right (0 abierto, 1 cerrado) o null sin blendshapes. */
    public final Double lid;
    /** Eye aspect ratio de los landmarks. */
    public final double ear;
    /** Apertura de la boca 0..1. */
    public final double jaw;
    public final double pitch;
    public final double yaw;

    public EyeSample(Double lid, double ear, double jaw, double pitch, double yaw) {
        this.lid = lid;
        this.ear = ear;
        this.jaw = jaw;
        this.pitch = pitch;
        this.yaw = yaw;
    }
}
