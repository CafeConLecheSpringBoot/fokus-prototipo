// Código generado con IA a partir de desktop/fokus/mood.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

/** Estados de ánimo que Fokus distingue por la expresión de la cara. No es un diagnóstico. */
public enum Mood {
    HAPPY("happy", "Contento", "Sonríes: se te ve de buen humor.", "#0c8f86"),
    CALM("calm", "Tranquilo", "Expresión relajada, sin gestos de tensión.", "#7fb8d6"),
    FOCUS("focus", "Concentrado", "Frunces un poco el ceño, como cuando te concentras.", "#2a4a68"),
    TENSE("tense", "Tenso", "Ceño fruncido y labios apretados. Suelta los hombros y respira hondo.", "#d0607a"),
    LOW("low", "Desanimado", "Comisuras hacia abajo y cejas caídas. Una pausa corta puede ayudar.", "#6a4cc0"),
    SURPRISE("surprise", "Sorprendido", "Cejas arriba y ojos muy abiertos.", "#b86e0b");

    public final String key;
    public final String title;
    public final String description;
    public final String color;

    Mood(String key, String title, String description, String color) {
        this.key = key;
        this.title = title;
        this.description = description;
        this.color = color;
    }

    public static Mood byKey(String key) {
        for (Mood m : values()) {
            if (m.key.equals(key)) {
                return m;
            }
        }
        return null;
    }
}
