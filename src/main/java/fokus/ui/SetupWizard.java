// Código generado con IA a partir de desktop/fokus/ui/main_window.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.control.Spinner;
import javafx.scene.control.ToggleButton;
import javafx.scene.control.ToggleGroup;
import javafx.scene.image.ImageView;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.StackPane;
import javafx.scene.layout.VBox;
import javafx.stage.Modality;
import javafx.stage.Stage;

import java.util.Map;

/** Configuración guiada en 4 pasos: bienvenida, fuente de datos, calibración y listo. */
class SetupWizard {
    /** Vista previa de la cámara; MainWindow la actualiza con cada imagen que llega. */
    final ImageView preview = new ImageView();
    private final MainWindow w;
    private final Stage stage = new Stage();
    private final StackPane body = new StackPane();
    private final Label stepLabel = Ui.label("", "small");
    private int step;
    private final Button back = Ui.button("Atrás", "ghost", e -> go(this.step - 1));
    private final Button next = Ui.button("Siguiente", "primary", e -> onNext());
    private String chosen;

    // paso de calibración
    private final Label camStatus = Ui.wrap("", "muted");
    private final Label checkFace = Ui.label("");
    private final Label checkLight = Ui.label("");
    private final Label checkFront = Ui.label("");
    private final Spinner<Integer> dist = new Spinner<Integer>(30, 120, 60);
    private final Button calBtn = Ui.button("Calibrar", "primary", e -> startCountdown());
    private final Label calMsg = Ui.wrap("", "muted");
    private int countdown = -1;
    private boolean calibrated;

    SetupWizard(MainWindow w, int step) {
        this.w = w;
        this.step = step;
        this.chosen = w.s.source;
        stage.initOwner(w.stage);
        stage.initModality(Modality.WINDOW_MODAL);
        stage.setTitle("Fokus · Configuración");
        HBox nav = Ui.row(10, stepLabel, Ui.spacer(), back, next);
        nav.setAlignment(Pos.CENTER_LEFT);
        VBox.setVgrow(body, Priority.ALWAYS);
        VBox root = new VBox(18, body, nav);
        root.getStyleClass().add("page");
        Scene sc = new Scene(root, 720, 560);
        sc.getStylesheets().addAll(w.stage.getScene().getStylesheets());
        stage.setScene(sc);
        stage.setOnHidden(e -> finish());
        preview.setFitWidth(320);
        preview.setFitHeight(240);
        preview.setPreserveRatio(true);
        dist.setPrefWidth(90);
        dist.setEditable(true);
    }

    void show() {
        go(step);
        stage.show();
    }

    void close() {
        stage.close();
    }

    private boolean finished;

    private void finish() {
        if (!finished) {
            finished = true;
            w.wizardClosed();
        }
    }

    private void go(int i) {
        step = Math.max(0, Math.min(3, i));
        countdown = -1;
        stepLabel.setText("Paso " + (step + 1) + " de 4");
        back.setVisible(step > 0);
        next.setText(step == 3 ? "Empezar sesión" : "Siguiente");
        next.setDisable(false);
        VBox v = new VBox(14);
        v.setAlignment(Pos.TOP_LEFT);
        switch (step) {
            case 0:
                v.getChildren().addAll(Ui.label("Hola, soy Fokus", "h1"),
                        Ui.wrap("Te ayudo a cuidar la vista, la postura y el descanso mientras estudias o trabajas "
                                + "con el ordenador. Miro seis cosas:", "muted"),
                        Ui.wrap("· Que no estés demasiado cerca de la pantalla.\n· Que haya luz suficiente.\n"
                                + "· Que la espalda esté recta.\n· Que la cabeza mire de frente.\n"
                                + "· Que no te estés quedando dormido.\n· Cómo va tu ánimo.", ""),
                        Ui.wrap("Cuando algo dura demasiado te aviso, y cada cierto tiempo te propongo un descanso. "
                                + "Todo se guarda solo en este ordenador.", "muted"));
                break;
            case 1:
                v.getChildren().addAll(Ui.label("¿Cómo quieres usarlo?", "h1"),
                        Ui.wrap("Puedes cambiarlo cuando quieras en «Ajustes».", "muted"));
                ToggleGroup g = new ToggleGroup();
                for (String k : Texts.SOURCES) {
                    ToggleButton b = Ui.option(Texts.SOURCE_TITLES.get(k), Texts.SOURCE_HELP.get(k));
                    b.setPrefHeight(76);
                    b.setToggleGroup(g);
                    b.setSelected(k.equals(chosen));
                    b.setOnAction(e -> {
                        b.setSelected(true);
                        chosen = k;
                    });
                    v.getChildren().add(b);
                }
                break;
            case 2:
                w.ensureCamera();
                calibrated = false;
                calMsg.setText("");
                calBtn.setDisable(false);
                StackPane frame = new StackPane(preview);
                frame.setStyle("-fx-background-color: #0f2c45; -fx-background-radius: 12;");
                frame.setMinSize(320, 240);
                frame.setMaxSize(320, 240);
                VBox checks = new VBox(8, Ui.label("Antes de calibrar", "h2"), checkFace, checkLight, checkFront,
                        camStatus);
                HBox top = new HBox(18, frame, checks);
                v.getChildren().addAll(Ui.label("Calibración", "h1"),
                        Ui.wrap("Siéntate a tu distancia de trabajo normal, con la espalda recta y mirando a la "
                                + "pantalla. Fokus toma esta posición como referencia.", "muted"),
                        top,
                        Ui.row(10, Ui.label("Distancia aproximada a la pantalla"), dist, Ui.label("cm", "muted"),
                                Ui.spacer(), calBtn),
                        calMsg);
                next.setText("Saltar");
                poll();
                break;
            default:
                boolean cam = "cam".equals(chosen);
                v.getChildren().addAll(Ui.label("Todo listo", "h1"),
                        Ui.wrap(cam ? (calibrated || w.calibration != null
                                ? "La cámara está calibrada. Empieza una sesión y Fokus te avisará si algo dura "
                                        + "demasiado."
                                : "No has calibrado: las medidas de distancia y postura serán aproximadas. Puedes "
                                        + "calibrar luego desde «Ajustes».")
                                : "Estás en «" + Texts.SOURCE_TITLES.get(chosen) + "». Desde «Ahora» puedes simular "
                                        + "situaciones para ver cómo reacciona Fokus.", "muted"),
                        Ui.wrap("Consejo: deja Fokus abierto en segundo plano. Los avisos aparecen aunque estés en "
                                + "otra ventana.", "muted"));
                break;
        }
        body.getChildren().setAll(v);
    }

    private void onNext() {
        if (step == 1) {
            w.setSource(chosen, true);
            go("cam".equals(chosen) ? 2 : 3);
        } else if (step == 3) {
            close();
            if (w.session == null) {
                w.begin();
            }
        } else {
            go(step + 1);
        }
    }

    /** Lo llama MainWindow cada segundo: actualiza las comprobaciones y la cuenta atrás. */
    void poll() {
        if (step != 2) {
            return;
        }
        Map<String, Object> st = w.cam != null ? w.cam.previewState() : null;
        boolean ready = st != null && Boolean.TRUE.equals(st.get("ready"));
        boolean face = st != null && Boolean.TRUE.equals(st.get("face"));
        Object l = st == null ? null : st.get("light");
        boolean light = l instanceof Number && ((Number) l).doubleValue() >= w.s.minLight;
        boolean front = st != null && Boolean.TRUE.equals(st.get("front"));
        check(checkFace, face, "Se ve tu cara", "No se ve tu cara");
        check(checkLight, light, "Hay luz suficiente", "Falta luz");
        check(checkFront, front, "Miras de frente", "Gira la cabeza hacia la pantalla");
        camStatus.setText(w.camStatus);
        if (!ready) {
            calBtn.setDisable(true);
        } else if (countdown < 0) {
            calBtn.setDisable(false);
        }
        if (countdown > 0) {
            calMsg.setText("Quieto… " + countdown);
            countdown--;
        } else if (countdown == 0) {
            countdown = -1;
            if (w.calibrate(dist.getValue())) {
                calibrated = true;
                calMsg.setText("Calibrado a " + dist.getValue() + " cm.");
                next.setText("Siguiente");
            } else {
                calMsg.setText("No se ve tu cara. Colócate delante de la cámara y vuelve a intentarlo.");
            }
            calBtn.setDisable(false);
        }
    }

    private void startCountdown() {
        countdown = 2;
        calBtn.setDisable(true);
        calMsg.setText("Quieto… 3");
    }

    private static void check(Label l, boolean ok, String yes, String no) {
        l.setText((ok ? "✔ " : "✖ ") + (ok ? yes : no));
        l.setStyle("-fx-text-fill: " + (ok ? Ui.TEAL : Ui.RED) + ";");
    }

    void cameraStatus(String msg) {
        camStatus.setText(msg);
    }

    void cameraFailed(String msg) {
        camStatus.setText(msg);
        if (step == 2) {
            calBtn.setDisable(true);
            calMsg.setText("No se puede usar la cámara. Pulsa «Saltar» y elige el modo demostración en «Ajustes».");
        }
    }
}
