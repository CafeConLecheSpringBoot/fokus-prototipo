// Código generado con IA a partir de desktop/fokus/ui/main_window.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import fokus.model.AlertType;
import fokus.model.Mood;
import fokus.storage.CsvFile;
import fokus.storage.MinuteRow;
import fokus.storage.SessionRow;
import fokus.storage.Store;
import fokus.util.Fmt;
import javafx.beans.property.ReadOnlyStringWrapper;
import javafx.collections.FXCollections;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.chart.BarChart;
import javafx.scene.chart.CategoryAxis;
import javafx.scene.chart.LineChart;
import javafx.scene.chart.NumberAxis;
import javafx.scene.chart.StackedBarChart;
import javafx.scene.chart.XYChart;
import javafx.scene.control.Alert;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.control.TableColumn;
import javafx.scene.control.TableView;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.VBox;
import javafx.stage.FileChooser;
import javafx.stage.Modality;
import javafx.stage.Stage;

import java.io.File;
import java.io.IOException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Pantalla «Mi semana»: resumen de los últimos 7 días, la última sesión y el historial. */
class WeekPage {
    final VBox root = new VBox();
    private final MainWindow w;
    private final Label inTitle = Ui.label("", "big");
    private final Label inDesc = Ui.wrap("", "muted");
    private final Map<String, Label[]> kpis = new LinkedHashMap<String, Label[]>();
    private final Widgets.MoodMixBar moodMix = new Widgets.MoodMixBar();
    private final Label moodLegend = Ui.wrap("", "muted");
    private final Label moodKpi = Ui.label("", "muted");
    private final StackedBarChart<String, Number> alertBars;
    private final BarChart<String, Number> timeBars;
    private final LineChart<String, Number> lastChart;
    private final Label lastLabel = Ui.wrap("", "muted");
    private final VBox tips = new VBox(8);
    private final TableView<String[]> table = new TableView<String[]>();
    private final Button clearBtn;
    private final Label sampleNote = Ui.wrap("Hay sesiones de ejemplo para que veas cómo queda. Se quitan solas al "
            + "borrar el historial o con «Quitar ejemplos».", "muted");

    WeekPage(MainWindow w) {
        this.w = w;
        root.getStyleClass().add("page");
        clearBtn = Ui.button("Quitar ejemplos", "ghost", e -> {
            w.store.deleteSamples();
            refresh();
        });
        root.getChildren().add(Ui.row(10, Ui.label("Mi semana", "h1"), Ui.spacer(), clearBtn,
                Ui.button("Abrir un CSV…", null, e -> openCsv()),
                Ui.button("Descargar mis datos (CSV)", null, e -> exportCsv())));

        VBox insight = Ui.card(null);
        insight.getChildren().addAll(inTitle, inDesc, sampleNote);
        root.getChildren().add(insight);

        GridPane kgrid = new GridPane();
        kgrid.setHgap(12);
        kgrid.setVgap(12);
        String[][] k = {{"time", "Tiempo trabajado"}, {"rate", "Avisos por hora"}, {"pos", "Buena postura"},
            {"dist", "Distancia media"}, {"head", "Cabeza de frente"}, {"fat", "Cansancio medio"}};
        for (int i = 0; i < k.length; i++) {
            Label v = Ui.label("–", "kpi");
            Label sub = Ui.label("", "muted");
            VBox c = Ui.card(null);
            c.setSpacing(2);
            c.getChildren().addAll(Ui.label(k[i][1], "small"), v, sub);
            kpis.put(k[i][0], new Label[] {v, sub});
            kgrid.add(c, i % 3, i / 3);
            GridPane.setHgrow(c, Priority.ALWAYS);
        }
        for (int c = 0; c < 3; c++) {
            javafx.scene.layout.ColumnConstraints cc = new javafx.scene.layout.ColumnConstraints();
            cc.setPercentWidth(100.0 / 3);
            kgrid.getColumnConstraints().add(cc);
        }
        root.getChildren().add(kgrid);

        VBox mood = Ui.card(null);
        moodMix.widthProperty().bind(mood.widthProperty().subtract(34));
        moodMix.widthProperty().addListener((o, a, b) -> refreshMood());
        mood.getChildren().addAll(Ui.row(10, Ui.label("Ánimo de la semana", "h2"), Ui.spacer(), moodKpi),
                moodMix, moodLegend);
        root.getChildren().add(mood);

        alertBars = new StackedBarChart<String, Number>(new CategoryAxis(), new NumberAxis());
        alertBars.setAnimated(false);
        alertBars.setPrefHeight(260);
        alertBars.setLegendVisible(true);
        timeBars = new BarChart<String, Number>(new CategoryAxis(), new NumberAxis());
        timeBars.setAnimated(false);
        timeBars.setLegendVisible(false);
        timeBars.setPrefHeight(260);
        VBox c1 = Ui.card(null);
        c1.getChildren().addAll(Ui.label("Avisos por día", "h2"), alertBars);
        VBox c2 = Ui.card(null);
        c2.getChildren().addAll(Ui.label("Tiempo por día (minutos)", "h2"), timeBars);
        HBox.setHgrow(c1, Priority.ALWAYS);
        HBox.setHgrow(c2, Priority.ALWAYS);
        root.getChildren().add(new HBox(14, c1, c2));

        lastChart = new LineChart<String, Number>(new CategoryAxis(), new NumberAxis(0, 100, 20));
        lastChart.setAnimated(false);
        lastChart.setPrefHeight(260);
        VBox c3 = Ui.card(null);
        c3.getChildren().addAll(Ui.label("Tu última sesión, minuto a minuto", "h2"), lastLabel, lastChart);
        VBox c4 = Ui.card(null);
        c4.getChildren().addAll(Ui.label("Qué puedes mejorar", "h2"), tips);
        c4.setPrefWidth(380);
        c4.setMinWidth(320);
        HBox.setHgrow(c3, Priority.ALWAYS);
        root.getChildren().add(new HBox(14, c3, c4));

        String[] cols = {"Inicio", "Fuente", "Duración", "Avisos", "Buena postura", "Distancia", "Cabeza de frente",
            "Ánimo"};
        for (int i = 0; i < cols.length; i++) {
            final int idx = i;
            TableColumn<String[], String> col = new TableColumn<String[], String>(cols[i]);
            col.setCellValueFactory(cd -> new ReadOnlyStringWrapper(cd.getValue()[idx]));
            col.setSortable(false);
            table.getColumns().add(col);
        }
        table.setColumnResizePolicy(TableView.CONSTRAINED_RESIZE_POLICY);
        table.setPrefHeight(300);
        table.setPlaceholder(Ui.label("Aún no hay sesiones.", "muted"));
        VBox c5 = Ui.card(null);
        c5.getChildren().addAll(Ui.label("Sesiones de los últimos 7 días", "h2"), table);
        root.getChildren().add(c5);
    }

    private List<SessionRow> rows;
    private final List<Object[]> moodParts = new ArrayList<Object[]>();

    void refresh() {
        Store store = w.store;
        LocalDate today = LocalDate.now();
        LocalDateTime start = today.minusDays(6).atStartOfDay();
        rows = store.sessionsSince(start);
        int tot = 0;
        int nAlerts = 0;
        for (SessionRow r : rows) {
            tot += r.durationS;
            nAlerts += r.alertTotal();
        }
        Map<String, Integer> byType = new LinkedHashMap<String, Integer>();
        for (AlertType t : AlertType.values()) {
            if (t != AlertType.BRK) {
                byType.put(t.key, 0);
            }
        }
        int presTot = 0;
        int presSum = 0;
        for (SessionRow r : rows) {
            for (Map.Entry<String, Integer> e : r.counts.entrySet()) {
                if (byType.containsKey(e.getKey())) {
                    byType.put(e.getKey(), byType.get(e.getKey()) + e.getValue());
                }
            }
            if (r.presentS != null) {
                presTot += r.durationS;
                presSum += r.presentS;
            }
        }
        List<Map.Entry<String, Integer>> by = new ArrayList<Map.Entry<String, Integer>>(byType.entrySet());
        by.sort((a, b) -> b.getValue() - a.getValue());
        Map.Entry<String, Integer> worst = !by.isEmpty() && by.get(0).getValue() > 0 ? by.get(0) : null;

        // días
        String[] dayNames = new String[7];
        int[] daySecs = new int[7];
        int[][] dayCounts = new int[7][AlertType.values().length];
        for (int i = 0; i < 7; i++) {
            LocalDate d = today.minusDays(6 - i);
            dayNames[i] = i == 6 ? "hoy" : Texts.WEEKDAYS[d.getDayOfWeek().getValue() - 1];
            for (SessionRow r : rows) {
                if (r.start.toLocalDate().equals(d)) {
                    daySecs[i] += r.durationS;
                    for (int k = 0; k < AlertType.values().length; k++) {
                        Integer n = r.counts.get(AlertType.values()[k].key);
                        dayCounts[i][k] += n == null ? 0 : n;
                    }
                }
            }
        }
        int wday = 0;
        int wmax = 0;
        for (int i = 0; i < 7; i++) {
            int sum = 0;
            for (int n : dayCounts[i]) {
                sum += n;
            }
            if (sum > wmax) {
                wmax = sum;
                wday = i;
            }
        }

        if (rows.isEmpty()) {
            inTitle.setText("Aún no hay sesiones esta semana");
            inDesc.setText("Empieza una sesión desde «Ahora»: se guarda sola cada 10 segundos y aquí verás tu resumen.");
        } else {
            inTitle.setText(worst != null ? "Tu punto débil esta semana: "
                    + AlertType.byKey(worst.getKey()).title.toLowerCase() + " (" + worst.getValue() + " "
                    + (worst.getValue() == 1 ? "aviso" : "avisos") + ")" : "Semana impecable: ningún aviso de hábitos");
            String txt = "Has trabajado " + Fmt.dur(tot)
                    + (presTot > 0 ? ", el " + Math.round(presSum * 100.0 / presTot) + " % en tu sitio" : "") + ".";
            if (wmax > 0) {
                txt += " El día con más avisos fue el "
                        + Texts.WEEKDAYS_LONG[today.minusDays(6 - wday).getDayOfWeek().getValue() - 1] + ".";
            }
            inDesc.setText(txt);
        }

        kpi("time", tot > 0 ? Fmt.dur(tot) : "0 min", rows.size() + " " + (rows.size() == 1 ? "sesión" : "sesiones"));
        kpi("rate", tot >= 60 ? String.format("%.1f", nAlerts / (tot / 3600.0)).replace('.', ',') : "–",
                "Cuanto menos, mejor");
        Double fav = wavg("fav");
        Double dist = wavg("dist");
        Double front = wavg("front");
        Double fat = wavg("fat");
        kpi("pos", fav == null ? "–" : Math.round(fav) + " %", "Del tiempo medido");
        kpi("dist", dist == null ? "–" : Math.round(dist) + " cm",
                (dist == null || dist < w.s.minDist ? "Ideal" : "Bien") + ": más de " + Fmt.num(w.s.minDist) + " cm");
        kpi("head", front == null ? "–" : Math.round(front) + " %", "Del tiempo medido");
        kpi("fat", fat == null ? "–" : String.valueOf(Math.round(fat)), "De 0 (despierto) a 100");

        // ánimo
        Map<String, Integer> mix = new LinkedHashMap<String, Integer>();
        for (Mood m : Mood.values()) {
            mix.put(m.key, 0);
        }
        for (SessionRow r : rows) {
            for (Map.Entry<String, Integer> e : r.moodMix.entrySet()) {
                if (mix.containsKey(e.getKey())) {
                    mix.put(e.getKey(), mix.get(e.getKey()) + e.getValue());
                }
            }
        }
        int mtot = 0;
        String top = null;
        int topV = 0;
        for (Map.Entry<String, Integer> e : mix.entrySet()) {
            mtot += e.getValue();
            if (e.getValue() > topV) {
                topV = e.getValue();
                top = e.getKey();
            }
        }
        moodParts.clear();
        List<String> leg = new ArrayList<String>();
        for (Mood m : Mood.values()) {
            if (mtot > 0 && mix.get(m.key) > 0) {
                double fr = mix.get(m.key) / (double) mtot;
                moodParts.add(new Object[] {m, fr});
                leg.add("■ " + m.title + " " + Math.round(fr * 100) + " %");
            }
        }
        refreshMood();
        moodLegend.setText(leg.isEmpty() ? "Aún no hay datos de ánimo: usa la cámara." : String.join("    ", leg));
        Double mood = wavg("mood");
        moodKpi.setText((top != null ? "Sobre todo: " + Mood.byKey(top).title.toLowerCase() : "")
                + (mood != null ? " · ánimo medio " + Math.round(mood) + "/100" : ""));

        // gráficas por día
        alertBars.getData().clear();
        for (int k = 0; k < AlertType.values().length; k++) {
            AlertType t = AlertType.values()[k];
            XYChart.Series<String, Number> sr = new XYChart.Series<String, Number>();
            sr.setName(t.title);
            for (int i = 0; i < 7; i++) {
                sr.getData().add(new XYChart.Data<String, Number>(dayNames[i], dayCounts[i][k]));
            }
            alertBars.getData().add(sr);
        }
        for (int k = 0; k < AlertType.values().length; k++) {
            String color = AlertType.values()[k].color;
            for (XYChart.Data<String, Number> d : alertBars.getData().get(k).getData()) {
                if (d.getNode() != null) {
                    d.getNode().setStyle("-fx-bar-fill: " + color + ";");
                }
            }
        }
        timeBars.getData().clear();
        XYChart.Series<String, Number> ts = new XYChart.Series<String, Number>();
        for (int i = 0; i < 7; i++) {
            ts.getData().add(new XYChart.Data<String, Number>(dayNames[i], Math.round(daySecs[i] / 60.0)));
        }
        timeBars.getData().add(ts);
        for (XYChart.Data<String, Number> d : ts.getData()) {
            if (d.getNode() != null) {
                d.getNode().setStyle("-fx-bar-fill: " + Ui.TEAL + ";");
            }
        }

        // consejos
        tips.getChildren().clear();
        int shown = 0;
        for (Map.Entry<String, Integer> e : by) {
            if (e.getValue() == 0 || shown == 3) {
                break;
            }
            tips.getChildren().add(tip(AlertType.byKey(e.getKey()).title + " · " + e.getValue() + " "
                    + (e.getValue() == 1 ? "aviso" : "avisos"), Texts.TIPS.get(e.getKey())));
            shown++;
        }
        if (shown == 0) {
            tips.getChildren().add(tip("Sin nada que corregir", "Mantén tus pausas: son lo que más ayuda a largo plazo."));
        }

        // última sesión
        Store.LastSession last = store.lastSessionMinutes();
        lastChart.getData().clear();
        if (last != null) {
            String[][] series = {{"Postura", Ui.TEAL}, {"Cansancio", Ui.VIOLET}, {"Ánimo", "#d0607a"},
                {"Cabeza de frente %", Ui.NAVY}};
            for (int sIdx = 0; sIdx < series.length; sIdx++) {
                XYChart.Series<String, Number> sr = new XYChart.Series<String, Number>();
                sr.setName(series[sIdx][0]);
                for (MinuteRow m : last.minutes) {
                    Double v = sIdx == 0 ? m.posture : sIdx == 1 ? m.fatigue : sIdx == 2 ? m.mood : m.headFront;
                    if (v != null) {
                        sr.getData().add(new XYChart.Data<String, Number>(m.t.format(Fmt.HM), v));
                    }
                }
                if (!sr.getData().isEmpty()) {
                    lastChart.getData().add(sr);
                }
            }
            int dow = last.start.getDayOfWeek().getValue() - 1;
            String dayName = Texts.WEEKDAYS_LONG[dow];
            lastLabel.setText(Character.toUpperCase(dayName.charAt(0)) + dayName.substring(1) + " "
                    + String.format("%02d/%02d", last.start.getDayOfMonth(), last.start.getMonthValue()) + ", "
                    + last.start.format(Fmt.HM) + " · " + Fmt.dur(last.durationS) + (last.live ? " · en curso" : ""));
        } else {
            lastLabel.setText("Aquí verás tu última sesión cuando dure al menos 2 minutos.");
        }

        // tabla
        List<String[]> data = new ArrayList<String[]>();
        for (SessionRow r : rows) {
            String tag = r.sample ? "  · ejemplo" : r.live ? "  · en curso" : "";
            String src = Texts.SOURCE_SHORT.containsKey(r.source) ? Texts.SOURCE_SHORT.get(r.source) : r.source;
            Mood m = r.topMood == null ? null : Mood.byKey(r.topMood);
            data.add(new String[] {
                Texts.WEEKDAYS[r.start.getDayOfWeek().getValue() - 1] + " "
                    + String.format("%02d/%02d ", r.start.getDayOfMonth(), r.start.getMonthValue())
                    + r.start.format(Fmt.HM) + tag,
                src, Fmt.dur(r.durationS), String.valueOf(r.alertTotal()),
                r.fav == null ? "–" : Math.round(r.fav) + " %",
                r.avgDist == null ? "–" : Math.round(r.avgDist) + " cm",
                r.frontPct == null ? "–" : Math.round(r.frontPct) + " %",
                m == null ? "–" : m.title});
        }
        table.setItems(FXCollections.observableArrayList(data));
        boolean has = store.hasSamples();
        clearBtn.setVisible(has);
        clearBtn.setManaged(has);
        sampleNote.setVisible(has);
        sampleNote.setManaged(has);
    }

    private void refreshMood() {
        moodMix.set(moodParts);
    }

    private static VBox tip(String title, String body) {
        Label t = Ui.label(title, "h2");
        t.setStyle("-fx-font-size: 14px;");
        VBox v = new VBox(2, t, Ui.wrap(body, "muted"));
        v.getStyleClass().add("soft");
        return v;
    }

    private void kpi(String key, String value, String sub) {
        kpis.get(key)[0].setText(value);
        kpis.get(key)[1].setText(sub);
    }

    /** Media ponderada por la duración de cada sesión. */
    private Double wavg(String key) {
        double sum = 0;
        double weight = 0;
        for (SessionRow r : rows) {
            Double v = "fav".equals(key) ? r.fav : "dist".equals(key) ? r.avgDist : "front".equals(key) ? r.frontPct
                    : "fat".equals(key) ? r.avgFat : r.avgMood;
            if (v != null && r.durationS > 0) {
                sum += v * r.durationS;
                weight += r.durationS;
            }
        }
        return weight > 0 ? sum / weight : null;
    }

    private void exportCsv() {
        FileChooser fc = new FileChooser();
        fc.setTitle("Guardar mis datos");
        fc.setInitialFileName("fokus-sesiones.csv");
        fc.getExtensionFilters().add(new FileChooser.ExtensionFilter("CSV", "*.csv"));
        File f = fc.showSaveDialog(w.stage);
        if (f == null) {
            return;
        }
        try {
            int n = w.store.exportCsv(f);
            w.toasts.show("Datos guardados", n + " sesiones en " + f.getPath(), Ui.TEAL, 5000);
        } catch (IOException ex) {
            error("No se pudo guardar el fichero", ex.getMessage());
        }
    }

    /** Abre un fichero CSV (por ejemplo, uno exportado antes), lo lee, lo separa y lo muestra en una tabla. */
    private void openCsv() {
        FileChooser fc = new FileChooser();
        fc.setTitle("Abrir un CSV");
        fc.getExtensionFilters().add(new FileChooser.ExtensionFilter("CSV", "*.csv"));
        File f = fc.showOpenDialog(w.stage);
        if (f == null) {
            return;
        }
        CsvFile csv;
        try {
            csv = CsvFile.read(f);
        } catch (IOException | IllegalArgumentException ex) {
            error("No se pudo leer el fichero", ex.getMessage());
            return;
        }
        TableView<List<String>> t = new TableView<List<String>>();
        for (int i = 0; i < csv.header.size(); i++) {
            final int idx = i;
            TableColumn<List<String>, String> col = new TableColumn<List<String>, String>(csv.header.get(i));
            col.setCellValueFactory(cd -> new ReadOnlyStringWrapper(cd.getValue().get(idx)));
            t.getColumns().add(col);
        }
        t.setItems(FXCollections.observableArrayList(csv.rows));
        VBox.setVgrow(t, Priority.ALWAYS);
        Label info = Ui.wrap(f.getName() + " · " + csv.rows.size() + " filas · " + csv.header.size() + " columnas",
                "muted");
        VBox box = new VBox(10, Ui.label("Contenido del CSV", "h2"), info, t);
        box.getStyleClass().add("page");
        box.setAlignment(Pos.TOP_LEFT);
        Stage st = new Stage();
        st.initOwner(w.stage);
        st.initModality(Modality.NONE);
        st.setTitle("Fokus · " + f.getName());
        Scene sc = new Scene(box, 1000, 560);
        sc.getStylesheets().addAll(w.stage.getScene().getStylesheets());
        st.setScene(sc);
        st.show();
    }

    private void error(String title, String msg) {
        Alert a = new Alert(Alert.AlertType.ERROR, msg);
        a.setHeaderText(title);
        a.initOwner(w.stage);
        a.showAndWait();
    }
}
