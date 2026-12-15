// Código generado con IA a partir de desktop/fokus/light.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

/**
 * Luz estimada a partir de la imagen de la webcam.
 *
 * <p>La cámara ajusta sola la exposición, así que con buena luz el brillo medio se queda en torno a
 * 40-50 de 100. El nivel se reescala para que ese punto cuente como luz buena, se mira también el brillo
 * de la cara y se detecta el contraluz (cara mucho más oscura que el fondo).
 */
public final class Light {
    static final double DARK = 8.0;
    static final double GOOD = 38.0;
    static final double BACKLIT_RATIO = 0.6;
    static final double BACKLIT_MIN_BG = 30.0;
    static final int BACKLIT_CAP = 30;

    private Light() {
    }

    /** Resultado: nivel 0-100 y si hay contraluz. */
    public static class Estimate {
        public final int level;
        public final boolean backlit;

        Estimate(int level, boolean backlit) {
            this.level = level;
            this.backlit = backlit;
        }
    }

    public static int level(double bright) {
        return (int) Math.round(Math.max(0.0, Math.min(1.0, (bright - DARK) / (GOOD - DARK))) * 100);
    }

    /** frameMean y faceMean en 0-100 (luminancia). faceMean puede ser null si no se ve la cara. */
    public static Estimate estimate(double frameMean, Double faceMean) {
        if (faceMean == null) {
            return new Estimate(level(frameMean), false);
        }
        boolean backlit = frameMean >= BACKLIT_MIN_BG && faceMean < BACKLIT_RATIO * frameMean;
        int lv = level((frameMean + faceMean) / 2);
        return new Estimate(backlit ? Math.min(lv, BACKLIT_CAP) : lv, backlit);
    }
}
