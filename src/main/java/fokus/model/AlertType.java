// Código generado con IA a partir de desktop/fokus/model.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

/** Tipos de aviso: nombre corto, mensaje, recomendación y color. */
public enum AlertType {
    DIST("dist", "Distancia", "Estás muy cerca de la pantalla",
            "Échate un poco hacia atrás: lo ideal es más de 60 cm.", "#0c8f86"),
    LIGHT("light", "Luz", "Hay poca luz",
            "Enciende una lámpara o abre la persiana para no forzar la vista.", "#b86e0b"),
    POST("post", "Postura", "Te estás encorvando",
            "Apoya la espalda, baja los hombros y sube la cabeza.", "#c43d3d"),
    HEAD("head", "Cabeza", "Tienes la cabeza girada",
            "Pon la pantalla justo delante de ti para no forzar el cuello.", "#2a4a68"),
    BRK("brk", "Descanso", "Hora de descansar",
            "Levántate, estira y mira lejos unos minutos.", "#9aa9b8"),
    SLEEP("sleep", "Sueño", "¿Te estás durmiendo?",
            "Llevas varios segundos con los ojos cerrados. Levántate o bebe agua.", "#6a4cc0"),
    FATIGUE("fatigue", "Cansancio", "Se te ve cansado",
            "Haz una pausa de 5 minutos: camina un poco o mira por la ventana.", "#a07ce0"),
    MOOD("mood", "Tensión", "Llevas un rato con el gesto tenso",
            "Suelta los hombros, relaja la mandíbula y respira hondo tres veces.", "#d0607a");

    public final String key;
    public final String title;
    public final String message;
    public final String advice;
    public final String color;

    AlertType(String key, String title, String message, String advice, String color) {
        this.key = key;
        this.title = title;
        this.message = message;
        this.advice = advice;
        this.color = color;
    }

    public static AlertType byKey(String key) {
        for (AlertType t : values()) {
            if (t.key.equals(key)) {
                return t;
            }
        }
        throw new IllegalArgumentException("Tipo de aviso desconocido: " + key);
    }
}
