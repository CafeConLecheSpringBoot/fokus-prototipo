// Código generado con IA a partir de desktop/fokus/model.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

/** Señales de cansancio de los últimos minutos. */
public class FatigueReading {
    /** Segundos que faltan para tener la línea base (0 = lista). */
    public int calibLeft;
    /** Segundos seguidos con los ojos cerrados. */
    public double closedFor;
    /** Porcentaje del último minuto con los ojos casi cerrados. */
    public double perclos;
    /** Parpadeos por minuto. */
    public double blinkRate;
    /** Duración media del parpadeo en milisegundos. */
    public double blinkMs;
    /** Parpadeos de 300 ms o más, por minuto. */
    public double longBlinks;
    /** Microsueños en 5 minutos. */
    public int micro;
    /** Bostezos en 5 minutos. */
    public int yawns;
    /** Cabezadas en 5 minutos. */
    public int nods;
    /** Fracción de fotogramas útiles (mirando a la pantalla). */
    public double valid = 1.0;

    public static FatigueReading calibrating(int left) {
        FatigueReading f = new FatigueReading();
        f.calibLeft = left;
        return f;
    }
}
