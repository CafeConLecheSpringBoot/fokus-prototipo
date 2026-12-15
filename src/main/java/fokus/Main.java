// Código generado con IA. Revisar antes de entregar.
package fokus;

import javafx.application.Application;

/**
 * Clase de arranque del jar. No extiende {@link Application} a propósito: si la clase principal fuera
 * una Application, Java 8 arrancaría JavaFX antes de main() y en un equipo sin pantalla (como el
 * servidor de GitHub Actions) fallaría incluso con --selftest.
 */
public final class Main {
    private Main() {
    }

    public static void main(String[] args) {
        for (String a : args) {
            if ("--selftest".equals(a)) {
                System.exit(App.selfTest() ? 0 : 1);
            }
        }
        Application.launch(App.class, args);
    }
}
