// Código generado con IA a partir de desktop/fokus/ui/main_window.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import fokus.logic.Calibration;
import fokus.model.AlertType;
import fokus.model.Reading;
import fokus.model.Settings;
import fokus.session.Session;
import fokus.session.TickResult;
import fokus.source.CameraSource;
import fokus.source.SimSource;
import fokus.storage.Store;
import fokus.util.Fmt;
import javafx.animation.KeyFrame;
import javafx.animation.Timeline;
import javafx.application.Platform;
import javafx.scene.Scene;
import javafx.scene.control.Label;
import javafx.scene.control.ScrollPane;
import javafx.scene.control.ToggleButton;
import javafx.scene.control.ToggleGroup;
import javafx.scene.image.Image;
import javafx.scene.layout.BorderPane;
import javafx.scene.layout.Priority;
import javafx.scene.layout.Region;
import javafx.scene.layout.StackPane;
import javafx.scene.layout.VBox;
import javafx.stage.Stage;
import javafx.util.Duration;

import java.io.ByteArrayInputStream;
import java.time.LocalDateTime;
import java.util.Base64;
import java.util.HashSet;
import java.util.Set;

/** Ventana principal: barra lateral, las tres pantallas y el control de la sesión. */
public class MainWindow {
    final Stage stage;
    final Store store;
    Settings s;
    Session session;
    final SimSource sim = new SimSource(false, null);
    final SimSource esp = new SimSource(true, null);
    CameraSource cam;
    Calibration calibration;
    TickResult lastRes;
    Reading lastReading;
    double dndUntil;
    final Set<Object[]> acked = new HashSet<Object[]>();
    String camStatus = "Cámara apagada.";
    Image camPreview;

    final NowPage now;
    final WeekPage week;
    final SettingsPage settings;
    final Toasts toasts = new Toasts();
    private final StackPane content = new StackPane();
    private final ToggleButton[] nav = new ToggleButton[3];
    private final ScrollPane[] pages = new ScrollPane[3];
    private final Label sideSource = Ui.wrap("", "");
    private final Timeline ticker;
    SetupWizard wizard;

    public MainWindow(Stage stage, Store store) {
        this.stage = stage;
        this.store = store;
        this.s = store.loadSettings();
        this.calibration = store.loadCalibration();
        store.closeOpenSessions();
        now = new NowPage(this);
        week = new WeekPage(this);
        settings = new SettingsPage(this);
        ticker = new Timeline(new KeyFrame(Duration.seconds(1), e -> tick()));
        ticker.setCycleCount(Timeline.INDEFINITE);
    }

    public Scene buildScene() {
        VBox side = new VBox();
        side.getStyleClass().add("side");
        side.setMinWidth(200);
        Label logo = Ui.label("Fokus", "logo");
        Label tag = Ui.wrap("Tu vista, tu postura y tu descanso", "");
        ToggleGroup group = new ToggleGroup();
        String[] names = {"Ahora", "Mi semana", "Ajustes"};
        VBox navBox = new VBox(4);
        navBox.setStyle("-fx-padding: 22 0 0 0;");
        for (int i = 0; i < 3; i++) {
            final int k = i;
            ToggleButton b = new ToggleButton(names[i]);
            b.setToggleGroup(group);
            b.setMaxWidth(Double.MAX_VALUE);
            b.setOnAction(e -> go(k));
            nav[i] = b;
            navBox.getChildren().add(b);
        }
        Region grow = new Region();
        VBox.setVgrow(grow, Priority.ALWAYS);
        side.getChildren().addAll(logo, tag, navBox, grow, sideSource,
                Ui.wrap("Versión 0.4 · Java " + System.getProperty("java.version"), ""));

        pages[0] = scroll(now.root);
        pages[1] = scroll(week.root);
        pages[2] = scroll(settings.root);
        content.getChildren().addAll(pages);
        StackPane center = new StackPane(content, toasts);
        StackPane.setAlignment(toasts, javafx.geometry.Pos.BOTTOM_RIGHT);

        BorderPane root = new BorderPane();
        root.setLeft(side);
        root.setCenter(center);
        Scene scene = new Scene(root, 1280, 860);
        scene.getStylesheets().add(MainWindow.class.getResource("/fokus/ui/fokus.css").toExternalForm());

        go(0);
        settings.sync();
        now.syncSliders();
        renderAll();
        week.refresh();
        ticker.play();
        if (!s.welcomed) {
            Platform.runLater(() -> openWizard(0));
        }
        return scene;
    }

    private static ScrollPane scroll(Region page) {
        ScrollPane sp = new ScrollPane(page);
        sp.setFitToWidth(true);
        sp.setHbarPolicy(ScrollPane.ScrollBarPolicy.NEVER);
        return sp;
    }

    void go(int i) {
        for (int k = 0; k < 3; k++) {
            pages[k].setVisible(k == i);
            nav[k].setSelected(k == i);
        }
        if (i == 1) {
            week.refresh();
        }
    }

    static double clock() {
        return System.nanoTime() / 1e9;
    }

    // ------------------------------------------------------------ ajustes y fuente

    void saveSettings() {
        store.saveSettings(s);
        sideSource.setText(Texts.SOURCE_TITLES.get(s.source));
    }

    void setSource(String key, boolean quiet) {
        if (key.equals(s.source)) {
            return;
        }
        if (session != null) {
            end();
        }
        s.source = key;
        saveSettings();
        if (!"cam".equals(key) && wizard == null) {
            releaseCamera();
        }
        settings.sync();
        renderAll();
        if (!quiet) {
            toasts.show("Fuente cambiada", Texts.SOURCE_TITLES.get(key) + ". Pulsa «Empezar sesión» cuando quieras.",
                    Ui.TEAL, 3500);
        }
    }

    SimSource demoSource() {
        return "esp".equals(s.source) ? esp : sim;
    }

    void ensureCamera() {
        if (cam != null) {
            return;
        }
        cam = new CameraSource(s.cameraIndex, calibration, new CameraSource.Listener() {
            @Override
            public void status(String msg) {
                Platform.runLater(() -> {
                    camStatus = msg;
                    now.renderCamera();
                    if (wizard != null) {
                        wizard.cameraStatus(msg);
                    }
                });
            }

            @Override
            public void failed(String msg) {
                Platform.runLater(() -> cameraFailed(msg));
            }

            @Override
            public void preview(String jpegBase64) {
                byte[] bytes = Base64.getDecoder().decode(jpegBase64);
                Image img = new Image(new ByteArrayInputStream(bytes));
                Platform.runLater(() -> {
                    camPreview = img;
                    now.preview.setImage(img);
                    if (wizard != null) {
                        wizard.preview.setImage(img);
                    }
                });
            }
        });
        cam.start();
    }

    void releaseCamera() {
        if (cam != null) {
            cam.close();
            cam = null;
        }
        camStatus = "Cámara apagada.";
        camPreview = null;
        now.preview.setImage(null);
        now.renderCamera();
    }

    private void cameraFailed(String msg) {
        camStatus = msg;
        if (cam != null) {
            cam.close();
            cam = null;
        }
        now.renderCamera();
        if (wizard != null) {
            wizard.cameraFailed(msg);
        } else {
            toasts.show("La cámara no funciona", msg + " Mientras tanto puedes usar el modo demostración.",
                    Ui.RED, 9000);
        }
    }

    /** Toma la posición actual como referencia. Devuelve false si no se ve la cara. */
    boolean calibrate(double cm) {
        if (cam == null) {
            return false;
        }
        Calibration c = cam.calibrate(cm);
        if (c == null) {
            return false;
        }
        calibration = c;
        store.saveCalibration(c);
        return true;
    }

    void openWizard(int step) {
        if (wizard == null) {
            wizard = new SetupWizard(this, step);
            wizard.show();
        }
    }

    void wizardClosed() {
        wizard = null;
        s.welcomed = true;
        saveSettings();
        if (session == null && !"cam".equals(s.source)) {
            releaseCamera();
        }
        renderAll();
    }

    // ------------------------------------------------------------ sesión

    void toggleSession() {
        if (session != null) {
            end();
        } else {
            begin();
        }
    }

    void begin() {
        if ("cam".equals(s.source)) {
            ensureCamera();
        }
        session = new Session(store, s,Texts.SOURCE_MODES.get(s.source), LocalDateTime.now());
        lastRes = null;
        lastReading = null;
        acked.clear();
        renderAll();
    }

    void end() {
        if (session != null) {
            Session ses = session;
            boolean saved = ses.end(LocalDateTime.now());
            if (saved) {
                toasts.show("Sesión guardada", Fmt.dur(ses.sec) + " · " + ses.alertTotal()
                        + " avisos. Tienes el resumen en «Mi semana».", Ui.TEAL, 5000);
            }
            session = null;
        }
        if (wizard == null) {
            releaseCamera();
        }
        lastRes = null;
        lastReading = null;
        renderAll();
        week.refresh();
    }

    void togglePause() {
        if (session != null) {
            session.paused = !session.paused;
            renderAll();
        }
    }

    void skipBreak() {
        if (session == null) {
            return;
        }
        if ("work".equals(session.pomo.phase)) {
            session.pomo.skipToBreak();
            toasts.show("Descanso", "Buen momento para levantarte. Volvemos en " + s.breakMin + " min.",
                    Ui.VIOLET, 5000);
        } else {
            session.pomo.phase = "work";
            session.pomo.left = session.pomo.workS;
        }
        now.renderPomo();
    }

    void toggleDnd() {
        double t = clock();
        if (dndUntil > t) {
            dndUntil = 0;
            toasts.show("Avisos activados", "Volvemos a avisarte con normalidad.", Ui.TEAL, 3500);
        } else {
            dndUntil = t + 30 * 60;
            toasts.show("No molestar", "Hasta las " + LocalDateTime.now().plusMinutes(30).format(Fmt.HM)
                    + " solo te avisaremos si parece que te duermes.", Ui.TEAL, 4500);
        }
        if (session != null) {
            session.rules.dndUntil = dndUntil;
        }
        renderAll();
    }

    void ack(Object[] alert) {
        acked.add(alert);
        now.renderAlerts();
    }

    void mute(String key) {
        if (session == null) {
            return;
        }
        session.rules.mute(key, clock() + 15 * 60);
        toasts.show("Aviso silenciado", AlertType.byKey(key).title + ": no te avisaremos hasta las "
                + LocalDateTime.now().plusMinutes(15).format(Fmt.HM) + ".", Ui.TEAL, 4000);
        now.renderAlerts();
    }

    /** Se llama una vez por segundo. */
    void tick() {
        if (wizard != null) {
            wizard.poll();
        }
        if (session == null || session.paused) {
            return;
        }
        double t = clock();
        LocalDateTime wall = LocalDateTime.now();
        session.rules.dndUntil = dndUntil;
        Reading r;
        if ("cam".equals(s.source)) {
            // Sin cámara (cargando o fallida) no se inventan datos ni se cuenta como ausencia: la sesión espera.
            r = cam != null ? cam.read(t) : null;
            if (r == null || Boolean.FALSE.equals(r.flags.get("cameraReady"))) {
                renderAll();
                return;
            }
        } else {
            r = demoSource().read(t);
        }
        TickResult res = session.tick(r, t, wall);
        lastRes = res;
        lastReading = r;
        for (String k : res.raised) {
            notifyAlert(k);
        }
        if (res.returnedAfter != null) {
            toasts.show("Bienvenido de vuelta", "Has estado fuera " + Fmt.dur(res.returnedAfter) + ".", Ui.TEAL, 5000);
        }
        if (res.breakOver) {
            toasts.show("Fin del descanso", "Vuelve cuando quieras: empieza otro bloque de concentración.",
                    Ui.TEAL, 5000);
        }
        now.render();
        if (pages[1].isVisible() && session.sec % 10 == 0) {
            week.refresh();
        }
    }

    private void notifyAlert(String k) {
        AlertType t = AlertType.byKey(k);
        now.renderAlerts();
        if (!s.alerts) {
            return;
        }
        toasts.show(t.message, t.advice, t.color, "sleep".equals(k) ? 8000 : 6000);
        if (s.sound) {
            int times = "sleep".equals(k) ? 3 : 1;
            for (int i = 0; i < times; i++) {
                Timeline beep = new Timeline(new KeyFrame(Duration.millis(i * 400 + 1),
                        e -> java.awt.Toolkit.getDefaultToolkit().beep()));
                beep.play();
            }
        }
    }

    void renderAll() {
        sideSource.setText(Texts.SOURCE_TITLES.get(s.source));
        now.render();
    }

    /** Al cerrar la ventana: se guarda la sesión y se para la cámara. */
    public void shutdown() {
        ticker.stop();
        if (session != null) {
            session.end(LocalDateTime.now());
            session = null;
        }
        if (cam != null) {
            cam.close();
        }
        if (wizard != null) {
            wizard.close();
        }
    }
}
