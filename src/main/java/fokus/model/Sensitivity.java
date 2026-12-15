// Código generado con IA a partir de desktop/fokus/model.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

/** Sensibilidad de los avisos: cuánto tiene que durar un problema y cada cuánto se repite el aviso. */
public enum Sensitivity {
    SUAVE("suave", "Suave", 20, 120, 70, 3,
            "Avisa cuando un problema dura 20 s y repite como mucho cada 2 minutos."),
    NORMAL("normal", "Normal", 10, 60, 60, 2,
            "Avisa cuando un problema dura 10 s y repite como mucho cada minuto. Recomendado."),
    ESTRICTA("estricta", "Estricta", 5, 30, 50, 1.5,
            "Avisa a los 5 s y repite cada 30 s. Útil para corregir un hábito concreto.");

    public final String key;
    public final String title;
    public final int persistS;
    public final int cooldownS;
    public final double fatMax;
    public final double sleepS;
    public final String note;

    Sensitivity(String key, String title, int persistS, int cooldownS, double fatMax, double sleepS, String note) {
        this.key = key;
        this.title = title;
        this.persistS = persistS;
        this.cooldownS = cooldownS;
        this.fatMax = fatMax;
        this.sleepS = sleepS;
        this.note = note;
    }

    public static Sensitivity byKey(String key) {
        for (Sensitivity s : values()) {
            if (s.key.equals(key)) {
                return s;
            }
        }
        return null;
    }
}
