// Código generado con IA a partir de desktop/fokus/paths.py (v0.3.1). Revisar antes de entregar.
package fokus.util;

import java.io.File;

/** Carpeta de datos del usuario según el sistema operativo. */
public final class AppPaths {
    private AppPaths() {
    }

    public static File dataDir() {
        String os = System.getProperty("os.name", "").toLowerCase();
        String home = System.getProperty("user.home");
        File d;
        String custom = System.getProperty("fokus.datos");
        if (custom != null && !custom.isEmpty()) {
            d = new File(custom); // java -Dfokus.datos=carpeta -jar fokus.jar (p. ej. para una demo limpia)
        } else if (os.contains("mac")) {
            d = new File(home, "Library/Application Support/Fokus");
        } else if (os.contains("win")) {
            String appdata = System.getenv("APPDATA");
            d = new File(appdata != null ? appdata : home, "Fokus");
        } else {
            String xdg = System.getenv("XDG_DATA_HOME");
            d = new File(xdg != null ? xdg : home + "/.local/share", "fokus");
        }
        if (!d.isDirectory() && !d.mkdirs()) {
            throw new IllegalStateException("No se pudo crear la carpeta de datos " + d);
        }
        return d;
    }
}
