// Código generado con IA a partir de desktop/fokus/ui/main_window.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import fokus.model.Sensitivity;
import fokus.model.Settings;
import javafx.geometry.Pos;
import javafx.scene.control.Alert;
import javafx.scene.control.ButtonType;
import javafx.scene.control.CheckBox;
import javafx.scene.control.Label;
import javafx.scene.control.Spinner;
import javafx.scene.control.SpinnerValueFactory;
import javafx.scene.control.TitledPane;
import javafx.scene.control.ToggleButton;
import javafx.scene.control.ToggleGroup;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.VBox;

import java.util.LinkedHashMap;
import java.util.Map;

/** Pantalla «Ajustes»: fuente de datos, sensibilidad, avisos, Pomodoro y ajustes avanzados. */
class SettingsPage {
    final VBox root = new VBox();
    private final MainWindow w;
    private final Map<String, ToggleButton> sources = new LinkedHashMap<String, ToggleButton>();
    private final Spinner<Integer> camIndex = new Spinner<Integer>(0, 9, 0);
    private final VBox camBox;
    private final Map<String, ToggleButton> sens = new LinkedHashMap<String, ToggleButton>();
    private final Label sensNote = Ui.wrap("", "muted");
    private final CheckBox alerts = new CheckBox("Mostrar avisos en pantalla");
    private final CheckBox sound = new CheckBox("Sonido con cada aviso");
    private final ToggleButton[] pomos = new ToggleButton[Settings.POMOS.length];
    private final Map<String, Spinner<Double>> fields = new LinkedHashMap<String, Spinner<Double>>();
    /** Mientras sync() rellena los controles, sus listeners no deben guardar nada. */
    private boolean syncing;

    SettingsPage(MainWindow w) {
        this.w = w;
        root.getStyleClass().add("page");
        root.getChildren().add(Ui.label("Ajustes", "h1"));

        // fuente
        VBox src = Ui.card(null);
        src.getChildren().add(Ui.label("De dónde salen los datos", "h2"));
        ToggleGroup g = new ToggleGroup();
        HBox opts = new HBox(12);
        for (String k : Texts.SOURCES) {
            ToggleButton b = Ui.option(Texts.SOURCE_TITLES.get(k), Texts.SOURCE_HELP.get(k));
            b.setPrefHeight(96);
            b.setPrefWidth(10); // reparto igual entre las tres opciones
            b.setAlignment(Pos.TOP_LEFT);
            b.setToggleGroup(g);
            b.setOnAction(e -> {
                if (syncing) {
                    return;
                }
                if (!b.isSelected()) {
                    b.setSelected(true);
                }
                w.setSource(k, false);
            });
            HBox.setHgrow(b, Priority.ALWAYS);
            sources.put(k, b);
            opts.getChildren().add(b);
        }
        src.getChildren().add(opts);
        camIndex.setPrefWidth(80);
        camIndex.valueProperty().addListener((o, a, b) -> {
            if (syncing || b == null) {
                return;
            }
            w.s.cameraIndex = b;
            w.saveSettings();
            if (w.cam != null && w.session == null) {
                w.releaseCamera();
            }
        });
        camBox = new VBox(8,
                Ui.row(10, Ui.label("Cámara número", "muted"), camIndex,
                        Ui.label("(0 es la integrada; prueba 1 si tienes otra conectada)", "muted")),
                Ui.row(10, Ui.button("Volver a calibrar", null, e -> w.openWizard(2)),
                        Ui.wrap("Siéntate a tu distancia de trabajo normal, con la espalda recta.", "muted")));
        src.getChildren().add(camBox);
        root.getChildren().add(src);

        // sensibilidad y avisos
        VBox sc = Ui.card(null);
        sc.getChildren().add(Ui.label("Avisos", "h2"));
        ToggleGroup sg = new ToggleGroup();
        HBox seg = new HBox(4);
        seg.getStyleClass().add("seg");
        for (Sensitivity s : Sensitivity.values()) {
            ToggleButton b = new ToggleButton(s.title);
            b.setToggleGroup(sg);
            b.setOnAction(e -> {
                if (syncing) {
                    return;
                }
                w.s.applySensitivity(s);
                w.saveSettings();
                sync();
            });
            sens.put(s.key, b);
            seg.getChildren().add(b);
        }
        sc.getChildren().addAll(Ui.row(12, Ui.label("Sensibilidad", "muted"), seg), sensNote);
        alerts.setOnAction(e -> {
            w.s.alerts = alerts.isSelected();
            sound.setDisable(!w.s.alerts);
            w.saveSettings();
        });
        sound.setOnAction(e -> {
            w.s.sound = sound.isSelected();
            w.saveSettings();
        });
        sc.getChildren().addAll(alerts, sound,
                Ui.wrap("Con «No molestar» (en «Ahora») los avisos se guardan pero no aparecen durante 30 minutos.",
                        "muted"));
        root.getChildren().add(sc);

        // pomodoro
        VBox pc = Ui.card(null);
        pc.getChildren().add(Ui.label("Bloques de concentración", "h2"));
        ToggleGroup pg = new ToggleGroup();
        HBox pseg = new HBox(4);
        pseg.getStyleClass().add("seg");
        for (int i = 0; i < pomos.length; i++) {
            final int[] p = Settings.POMOS[i];
            ToggleButton b = new ToggleButton(p[0] + " min + " + p[1] + " de descanso");
            b.setToggleGroup(pg);
            b.setOnAction(e -> {
                if (syncing) {
                    return;
                }
                w.s.pomoMin = p[0];
                w.s.breakMin = p[1];
                w.saveSettings();
                sync();
            });
            pomos[i] = b;
            pseg.getChildren().add(b);
        }
        pc.getChildren().addAll(pseg, Ui.wrap("Los cambios se aplican en el siguiente bloque.", "muted"));
        root.getChildren().add(pc);

        // avanzado
        GridPane grid = new GridPane();
        grid.setHgap(14);
        grid.setVgap(10);
        int row = 0;
        for (Object[] f : Texts.FIELDS) {
            final String key = (String) f[0];
            double min = ((Number) f[3]).doubleValue();
            double max = ((Number) f[4]).doubleValue();
            double step = ((Number) f[5]).doubleValue();
            Spinner<Double> sp = new Spinner<Double>(
                    new SpinnerValueFactory.DoubleSpinnerValueFactory(min, max, min, step));
            sp.setEditable(true);
            sp.setPrefWidth(110);
            sp.valueProperty().addListener((o, a, b) -> {
                if (syncing || b == null) {
                    return;
                }
                w.s.set(key, b);
                if (isSensitivityField(key)) {
                    w.s.sens = "custom";
                }
                w.saveSettings();
                syncSegments();
            });
            fields.put(key, sp);
            Label name = Ui.label((String) f[1]);
            name.setStyle("-fx-font-weight: bold;");
            grid.add(name, 0, row);
            grid.add(sp, 1, row);
            grid.add(Ui.wrap((String) f[2], "muted"), 2, row);
            row++;
        }
        TitledPane adv = new TitledPane("Ajustes avanzados", new VBox(10,
                Ui.wrap("Cambiar la espera, el tiempo entre avisos, los ojos cerrados o el cansancio pone la "
                        + "sensibilidad en «personalizada».", "muted"), grid));
        adv.setExpanded(false);
        root.getChildren().add(adv);

        // otros
        VBox oc = Ui.card(null);
        oc.getChildren().add(Ui.label("Otros", "h2"));
        HBox ob = Ui.row(10, Ui.button("Ver la configuración guiada", null, e -> w.openWizard(0)),
                Ui.button("Borrar todo el historial", "danger", e -> deleteAll()));
        ob.setAlignment(Pos.CENTER_LEFT);
        oc.getChildren().addAll(ob, Ui.wrap("Tus datos se guardan solo en este ordenador, en "
                + fokus.util.AppPaths.dataDir().getPath() + ".", "muted"));
        root.getChildren().add(oc);
    }

    private static boolean isSensitivityField(String key) {
        return "persist_s".equals(key) || "cooldown_s".equals(key) || "sleep_s".equals(key) || "fat_max".equals(key);
    }

    /** Pone los controles con los valores actuales de los ajustes. */
    void sync() {
        syncing = true;
        try {
            for (Map.Entry<String, ToggleButton> e : sources.entrySet()) {
                e.getValue().setSelected(e.getKey().equals(w.s.source));
            }
            boolean cam = "cam".equals(w.s.source);
            camBox.setVisible(cam);
            camBox.setManaged(cam);
            camIndex.getValueFactory().setValue(w.s.cameraIndex);
            alerts.setSelected(w.s.alerts);
            sound.setSelected(w.s.sound);
            sound.setDisable(!w.s.alerts);
            for (Map.Entry<String, Spinner<Double>> e : fields.entrySet()) {
                e.getValue().getValueFactory().setValue(w.s.get(e.getKey()));
            }
            syncSegments();
        } finally {
            syncing = false;
        }
    }

    private void syncSegments() {
        boolean old = syncing;
        syncing = true;
        Sensitivity cur = Sensitivity.byKey(w.s.sens);
        for (Map.Entry<String, ToggleButton> e : sens.entrySet()) {
            e.getValue().setSelected(cur != null && e.getKey().equals(cur.key));
        }
        sensNote.setText(cur != null ? cur.note
                : "Personalizada: espera " + w.s.persistS + " s y repite cada " + w.s.cooldownS + " s.");
        for (int i = 0; i < pomos.length; i++) {
            pomos[i].setSelected(Settings.POMOS[i][0] == w.s.pomoMin && Settings.POMOS[i][1] == w.s.breakMin);
        }
        Spinner<Double> pm = fields.get("pomo_min");
        if (pm != null && pm.getValue() != null && pm.getValue() != w.s.pomoMin) {
            pm.getValueFactory().setValue((double) w.s.pomoMin);
            fields.get("break_min").getValueFactory().setValue((double) w.s.breakMin);
        }
        for (String k : new String[] {"persist_s", "cooldown_s", "sleep_s", "fat_max"}) {
            Spinner<Double> sp = fields.get(k);
            if (sp != null && sp.getValue() != null && sp.getValue() != w.s.get(k)) {
                sp.getValueFactory().setValue(w.s.get(k));
            }
        }
        syncing = old;
    }

    private void deleteAll() {
        Alert a = new Alert(Alert.AlertType.CONFIRMATION,
                "Se borran todas tus sesiones y mediciones. No se puede deshacer.", ButtonType.CANCEL, ButtonType.OK);
        a.setHeaderText("¿Borrar todo el historial?");
        a.initOwner(w.stage);
        if (a.showAndWait().orElse(ButtonType.CANCEL) == ButtonType.OK) {
            if (w.session != null) {
                w.end();
            }
            w.store.deleteAll();
            w.week.refresh();
            w.toasts.show("Historial borrado", "Empiezas de cero.", Ui.TEAL, 3000);
        }
    }
}
