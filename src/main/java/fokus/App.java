// Código generado con IA a partir de desktop/fokus/__main__.py (v0.3.1). Revisar antes de entregar.
package fokus;

import fokus.model.Settings;
import fokus.session.Session;
import fokus.session.TickResult;
import fokus.source.SimSource;
import fokus.storage.SessionRow;
import fokus.storage.Store;
import fokus.ui.MainWindow;
import fokus.util.AppPaths;
import javafx.application.Application;
import javafx.stage.Stage;

import java.io.File;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Random;

/**
 * Punto de entrada de Fokus.
 *
 * <ul>
 *   <li>{@code java -jar fokus.jar}: abre la aplicación (JavaFX).</li>
 *   <li>{@code java -jar fokus.jar --selftest}: prueba rápida sin ventana (la usa la integración continua).</li>
 * </ul>
 */
public class App extends Application {
    private Store store;
    private MainWindow window;

    public static void main(String[] args) {
        for (String a : args) {
            if ("--selftest".equals(a)) {
                System.exit(selfTest() ? 0 : 1);
            }
        }
        launch(args);
    }

    @Override
    public void start(Stage stage) {
        store = new Store(new File(AppPaths.dataDir(), "fokus.db"));
        store.closeOpenSessions();
        store.seedSamplesIfEmpty(LocalDateTime.now());
        window = new MainWindow(stage, store);
        stage.setTitle("Fokus");
        stage.setScene(window.buildScene());
        stage.setOnCloseRequest(e -> window.shutdown());
        // Que quepa en pantallas pequeñas (portátiles con escalado al 125 % o 150 %)
        javafx.geometry.Rectangle2D vb = javafx.stage.Screen.getPrimary().getVisualBounds();
        stage.setWidth(Math.min(1280, vb.getWidth() - 40));
        stage.setHeight(Math.min(860, vb.getHeight() - 40));
        stage.setMinWidth(Math.min(1000, vb.getWidth() - 40));
        stage.setMinHeight(Math.min(700, vb.getHeight() - 40));
        stage.centerOnScreen();
        stage.show();
    }

    @Override
    public void stop() {
        if (window != null) {
            window.shutdown();
        }
        if (store != null) {
            store.close();
        }
    }

    /** Base de datos en memoria + datos de ejemplo + una sesión simulada de 30 s. */
    static boolean selfTest() {
        try (Store s = new Store()) {
            LocalDateTime now = LocalDateTime.now();
            s.seedSamplesIfEmpty(now);
            int before = s.sessionsSince(now.minusDays(7)).size();
            Session ses = new Session(s, new Settings(), "SIMULATED", now);
            SimSource sim = new SimSource(false, new Random(1));
            sim.d = 40; // demasiado cerca: debe saltar el aviso de distancia
            int raised = 0;
            for (int i = 1; i <= 30; i++) {
                TickResult r = ses.tick(sim.read(i), i, now.plusSeconds(i));
                raised += r.raised.size();
            }
            boolean saved = ses.end(now.plusSeconds(30));
            List<SessionRow> rows = s.sessionsSince(now.minusDays(7));
            boolean ok = saved && rows.size() == before + 1 && raised > 0;
            System.out.println("selftest " + (ok ? "OK" : "FALLO") + ": " + rows.size() + " sesiones, " + raised
                    + " avisos en la sesión simulada");
            return ok;
        } catch (RuntimeException ex) {
            ex.printStackTrace();
            return false;
        }
    }
}
