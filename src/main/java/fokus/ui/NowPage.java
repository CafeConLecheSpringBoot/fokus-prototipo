// Código generado con IA a partir de desktop/fokus/ui/main_window.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import fokus.logic.FatigueScore;
import fokus.model.AlertType;
import fokus.model.FatigueReading;
import fokus.model.HeadInfo;
import fokus.model.Mood;
import fokus.model.Reading;
import fokus.model.Settings;
import fokus.session.Session;
import fokus.session.TickResult;
import fokus.logic.RuleEngine;
import fokus.source.SimSource;
import fokus.util.Fmt;
import fokus.util.Json;
import javafx.geometry.Pos;
import javafx.scene.chart.LineChart;
import javafx.scene.chart.NumberAxis;
import javafx.scene.chart.XYChart;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.control.Slider;
import javafx.scene.control.TextArea;
import javafx.scene.control.TitledPane;
import javafx.scene.control.ToggleButton;
import javafx.scene.image.ImageView;
import javafx.scene.layout.FlowPane;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.StackPane;
import javafx.scene.layout.VBox;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Pantalla «Ahora»: cómo vas en este momento. */
class NowPage {
    final VBox root = new VBox();
    private final MainWindow w;
    private final Widgets.Hero hero = new Widgets.Hero();
    private final Map<String, Widgets.CheckTile> tiles = new LinkedHashMap<String, Widgets.CheckTile>();
    private final Button toggleBtn;
    private final Button pauseBtn;
    private final VBox banner;
    private final Widgets.Ring ring = new Widgets.Ring();
    private final Label pomoNext = Ui.wrap("", "muted");
    private final Button skipBtn;
    private final Button dndBtn;
    private final VBox alertList = new VBox();
    private final VBox demo;
    private final Label demoNote = Ui.wrap("", "muted");
    private final Map<String, ToggleButton> chips = new LinkedHashMap<String, ToggleButton>();
    private final Map<String, Slider> sliders = new LinkedHashMap<String, Slider>();
    private final VBox camCard;
    final ImageView preview = new ImageView();
    private final Label camStatus = Ui.wrap("", "muted");
    private final Label camInfo = Ui.wrap("", "muted");
    private final Map<String, Label> angles = new LinkedHashMap<String, Label>();
    private final XYChart.Series<Number, Number> distSeries = new XYChart.Series<Number, Number>();
    private final XYChart.Series<Number, Number> limitSeries = new XYChart.Series<Number, Number>();
    private final TextArea payload = new TextArea("Empieza una sesión para ver la lectura.");

    NowPage(MainWindow w) {
        this.w = w;
        root.getStyleClass().add("page");

        pauseBtn = Ui.button("Pausar", null, e -> w.togglePause());
        toggleBtn = Ui.button("Empezar sesión", "primary", e -> w.toggleSession());
        root.getChildren().add(Ui.row(10, Ui.label("Ahora", "h1"), Ui.spacer(), pauseBtn, toggleBtn));

        banner = new VBox();
        banner.getStyleClass().add("banner");
        Label bl = Ui.wrap("¿Primera vez? Configura Fokus en un minuto: elige cómo medir y deja que aprenda cómo "
                + "te sientas.", "");
        HBox.setHgrow(bl, Priority.ALWAYS);
        banner.getChildren().add(Ui.row(10, bl, Ui.button("Configurar", "primary", e -> w.openWizard(0))));
        root.getChildren().addAll(banner, hero);

        GridPane grid = new GridPane();
        grid.setHgap(12);
        grid.setVgap(12);
        String[] names = {"Distancia", "Luz", "Postura", "Cabeza", "Cansancio", "Ánimo"};
        for (int i = 0; i < Texts.CHECKS.length; i++) {
            String k = Texts.CHECKS[i];
            Widgets.CheckTile t = new Widgets.CheckTile(names[i], Texts.HELP.get(k), "head".equals(k),
                    "mood".equals(k));
            tiles.put(k, t);
            grid.add(t, i % 3, i / 3);
            GridPane.setHgrow(t, Priority.ALWAYS);
        }
        for (int c = 0; c < 3; c++) {
            javafx.scene.layout.ColumnConstraints cc = new javafx.scene.layout.ColumnConstraints();
            cc.setPercentWidth(100.0 / 3);
            grid.getColumnConstraints().add(cc);
        }
        root.getChildren().add(grid);

        // pausas y avisos
        skipBtn = Ui.button("Descansar ahora", null, e -> w.skipBreak());
        VBox pomoCard = Ui.card(null);
        pomoCard.getChildren().addAll(Ui.label("Pausas", "h2"),
                Ui.row(16, ring, new VBox(10, pomoNext, skipBtn)));
        dndBtn = Ui.button("No molestar 30 min", null, e -> w.toggleDnd());
        VBox alertCard = Ui.card(null);
        alertCard.getChildren().addAll(Ui.row(10, Ui.label("Avisos", "h2"), Ui.spacer(), dndBtn), alertList);
        HBox.setHgrow(pomoCard, Priority.ALWAYS);
        HBox.setHgrow(alertCard, Priority.ALWAYS);
        pomoCard.setPrefWidth(420);
        alertCard.setPrefWidth(580);
        root.getChildren().add(new HBox(14, pomoCard, alertCard));

        // modo demostración
        demo = Ui.card("demo");
        FlowPane chipBox = new FlowPane(8, 8);
        for (Object[] sc : Texts.SCENARIOS) {
            final String key = (String) sc[0];
            final boolean toggle = (Boolean) sc[2];
            ToggleButton b = new ToggleButton((String) sc[1]);
            b.getStyleClass().add("chip");
            b.setOnAction(e -> {
                if (!toggle) {
                    b.setSelected(false);
                }
                scenario(key, b.isSelected());
            });
            chips.put(key, b);
            chipBox.getChildren().add(b);
        }
        VBox fine = new VBox(6);
        Object[][] sl = {{"d", "Distancia", 30, 100, " cm"}, {"l", "Luz", 0, 100, ""}, {"p", "Postura", 0, 100, ""},
            {"yaw", "Giro cabeza", -50, 50, "°"}, {"roll", "Ladeo cabeza", -30, 30, "°"}};
        for (Object[] x : sl) {
            final String key = (String) x[0];
            final String unit = (String) x[4];
            Slider s = new Slider((Integer) x[2], (Integer) x[3], 0);
            Label out = Ui.label("", "");
            out.setMinWidth(56);
            out.setAlignment(Pos.CENTER_RIGHT);
            s.valueProperty().addListener((o, a, v) -> {
                setSim(key, v.doubleValue());
                out.setText(Math.round(v.doubleValue()) + unit);
            });
            HBox.setHgrow(s, Priority.ALWAYS);
            Label n = Ui.label((String) x[1], "");
            n.setMinWidth(110);
            fine.getChildren().add(Ui.row(10, n, s, out));
            sliders.put(key, s);
        }
        TitledPane finePane = new TitledPane("Ajuste fino", fine);
        finePane.setExpanded(false);
        demo.getChildren().addAll(Ui.row(10, Ui.label("Modo demostración", "h2"), Ui.spacer(),
                Ui.button("Usar mi cámara", "ghost", e -> w.go(2))), demoNote, chipBox, finePane);
        root.getChildren().add(demo);

        // cámara
        camCard = Ui.card(null);
        preview.setFitWidth(320);
        preview.setFitHeight(240);
        preview.setPreserveRatio(true);
        StackPane prevBox = new StackPane(Ui.label("Sin imagen", "muted"), preview);
        prevBox.setMinSize(320, 240);
        prevBox.setMaxSize(320, 240);
        prevBox.setStyle("-fx-background-color: black; -fx-background-radius: 10;");
        GridPane ag = new GridPane();
        ag.setHgap(8);
        ag.setVgap(8);
        String[][] an = {{"yaw", "Giro"}, {"pitch", "Arriba / abajo"}, {"roll", "Ladeo"},
            {"cam", "Ángulo de tu cara respecto a la cámara"}};
        for (int i = 0; i < an.length; i++) {
            Label box = Ui.wrap("", "soft");
            box.setMaxWidth(Double.MAX_VALUE);
            box.setUserData(an[i][1]);
            angles.put(an[i][0], box);
            if ("cam".equals(an[i][0])) {
                ag.add(box, 0, 1, 3, 1);
            } else {
                ag.add(box, i, 0);
            }
        }
        VBox camText = new VBox(10, camStatus, ag, camInfo, Ui.wrap("Solo se usan números (distancia, apertura de "
                + "ojos, giro de la cabeza). La imagen no sale de tu equipo.", "muted"));
        HBox.setHgrow(camText, Priority.ALWAYS);
        camCard.getChildren().addAll(Ui.row(10, Ui.label("Tu cámara", "h2"), Ui.spacer(),
                Ui.button("Volver a calibrar", null, e -> w.openWizard(2))),
                new HBox(16, prevBox, camText));
        root.getChildren().add(camCard);

        // detalles técnicos
        NumberAxis x = new NumberAxis(0, 180, 30);
        x.setLabel("segundos");
        NumberAxis y = new NumberAxis(20, 110, 10);
        y.setLabel("cm");
        LineChart<Number, Number> chart = new LineChart<Number, Number>(x, y);
        chart.setCreateSymbols(false);
        chart.setAnimated(false);
        chart.setLegendVisible(false);
        chart.setPrefHeight(300);
        distSeries.setName("Distancia");
        limitSeries.setName("Mínimo");
        chart.getData().add(limitSeries);
        chart.getData().add(distSeries);
        payload.setEditable(false);
        payload.setPrefRowCount(16);
        VBox l1 = new VBox(8, Ui.label("Distancia en los últimos 3 minutos", "h2"), chart);
        VBox l2 = new VBox(8, Ui.label("Lectura enviada al backend", "h2"), payload,
                Ui.wrap("El mismo JSON llega con cámara, demostración o sensores ESP32 (RNF-04). Las reglas y la "
                        + "base de datos (SQLite) corren en local.", "muted"));
        HBox.setHgrow(l1, Priority.ALWAYS);
        HBox.setHgrow(l2, Priority.ALWAYS);
        TitledPane tech = new TitledPane("Detalles técnicos", new HBox(16, l1, l2));
        tech.setExpanded(false);
        root.getChildren().add(tech);
    }

    // ------------------------------------------------------------ modo demostración

    private void setSim(String key, double v) {
        SimSource sim = w.demoSource();
        if ("d".equals(key)) {
            sim.d = v;
        } else if ("l".equals(key)) {
            sim.l = v;
        } else if ("p".equals(key)) {
            sim.p = v;
        } else if ("yaw".equals(key)) {
            sim.yaw = v;
        } else if ("roll".equals(key)) {
            sim.roll = v;
        }
    }

    void syncSliders() {
        SimSource sim = w.demoSource();
        sliders.get("d").setValue(sim.d);
        sliders.get("l").setValue(sim.l);
        sliders.get("p").setValue(sim.p);
        sliders.get("yaw").setValue(sim.yaw);
        sliders.get("roll").setValue(sim.roll);
    }

    private void scenario(String key, boolean checked) {
        double t = MainWindow.clock();
        SimSource sim = w.demoSource();
        if ("ok".equals(key)) {
            sim.normal();
            sim.d = 64;
            sim.l = 58;
            sim.p = 86;
            sim.yaw = 0;
            sim.roll = 0;
            for (ToggleButton b : chips.values()) {
                b.setSelected(false);
            }
        } else if ("near".equals(key)) {
            sim.d = 42;
        } else if ("dark".equals(key)) {
            sim.l = 18;
        } else if ("slouch".equals(key)) {
            sim.p = 40;
        } else if ("side".equals(key)) {
            sim.yaw = sim.yaw > 20 ? 0 : 35;
        } else if ("tilt".equals(key)) {
            sim.roll = sim.roll > 10 ? 0 : 20;
        } else if ("away".equals(key)) {
            sim.away = checked;
        } else if ("drowsy".equals(key)) {
            sim.drowsy = checked;
        } else if ("sleep".equals(key)) {
            sim.sleepSince = checked ? t : null;
        } else if ("yawn".equals(key)) {
            sim.yawns.add(t);
        } else if ("nod".equals(key)) {
            sim.nods.add(t);
        } else if (key.startsWith("m_")) {
            sim.mood = checked ? key.substring(2) : "calm";
            for (Map.Entry<String, ToggleButton> e : chips.entrySet()) {
                if (e.getKey().startsWith("m_") && !e.getKey().equals(key)) {
                    e.getValue().setSelected(false);
                }
            }
        }
        syncSliders();
        if (w.session == null) {
            w.toasts.show("Empieza una sesión", "Pulsa «Empezar sesión» para ver cómo responde Fokus.", Ui.TEAL, 3500);
        }
    }

    // ------------------------------------------------------------ pintar

    private String waitText(String key) {
        Session ses = w.session;
        if (ses == null) {
            return "";
        }
        RuleEngine.State st = ses.rules.state(key);
        Double watching = ses.rules.watching(key, MainWindow.clock());
        if (watching == null || st == null) {
            return "";
        }
        return " Avisamos en " + Math.max(0, Math.round(st.persist - watching)) + " s.";
    }

    /** Estado de cada comprobación: {estado, etiqueta, valor, explicación, barra}. */
    private Map<String, Object[]> checks() {
        Settings s = w.s;
        Map<String, Object[]> out = new LinkedHashMap<String, Object[]>();
        for (String k : Texts.CHECKS) {
            out.put(k, new Object[] {"off", "Sin datos", "–", "", null});
        }
        TickResult res = w.lastRes;
        Reading r = w.lastReading;
        if (w.session == null || res == null) {
            return out;
        }
        Map<String, Object> p = res.payload;
        Double d = (Double) p.get("distanceCm");
        Double lt = (Double) p.get("lightEstimate");
        Double ps = (Double) p.get("postureScore");
        if (d != null) {
            boolean ok = d >= s.minDist;
            out.put("dist", new Object[] {ok ? "ok" : "warn", ok ? "Bien" : "Corrige", Math.round(d) + " cm",
                (ok ? "Buena distancia." : "Demasiado cerca: ideal más de " + Fmt.num(s.minDist) + " cm.")
                    + waitText("dist"), (d - 30) / 60});
        } else if (res.away) {
            out.put("dist", new Object[] {"off", "Sin datos", "–", "No te vemos.", null});
        }
        if (lt != null) {
            boolean ok = lt >= s.minLight;
            @SuppressWarnings("unchecked")
            boolean back = Boolean.TRUE.equals(((Map<String, Object>) p.get("qualityFlags")).get("backlit"));
            String word = !ok ? (back ? "Contraluz" : "Poca luz") : lt < s.minLight + 20 ? "Luz justa" : "Buena luz";
            String hint = (back ? "La luz te viene de detrás y la cara sale oscura. " : "") + "Nivel "
                    + Math.round(lt) + " de 100.";
            out.put("light", new Object[] {ok ? "ok" : "warn", ok ? "Bien" : "Corrige", word,
                hint + waitText("light"), lt / 100});
        }
        if (ps != null) {
            boolean ok = ps >= s.posMin;
            out.put("post", new Object[] {ok ? "ok" : "warn", ok ? "Bien" : "Corrige",
                ok ? "Espalda recta" : "Te encorvas",
                (ok ? "Cabeza y hombros en su sitio." : "Endereza la espalda y sube la cabeza.") + waitText("post"),
                ps / 100});
        }
        HeadInfo hi = res.head;
        if (hi != null) {
            out.put("head", new Object[] {hi.bad ? "warn" : "ok",
                hi.bad ? "Corrige" : "front".equals(hi.key) ? "Bien" : "Atención", hi.label,
                hi.detail + waitText("head"), null});
        } else if ("esp".equals(s.source)) {
            out.put("head", new Object[] {"off", "Sin datos", "–", "Los sensores no pueden ver tu cabeza.", null});
        }
        FatigueReading f = r == null ? null : r.fatigue;
        Double fs = (Double) p.get("fatigueScore");
        if (f != null && f.calibLeft > 0) {
            out.put("fatigue", new Object[] {"off", "Aprendiendo", "Calibrando",
                "Mira a la pantalla con normalidad " + f.calibLeft + " s.", null});
        } else if (fs != null) {
            Double ec = (Double) p.get("eyesClosedSec");
            boolean sl = ec != null && ec >= s.sleepS;
            String state = sl || fs >= s.fatMax ? "bad" : fs >= 30 ? "warn" : "ok";
            String pill = sl ? "¡Alerta!" : fs >= s.fatMax ? "Corrige" : fs >= 30 ? "Atención" : "Bien";
            String level = FatigueScore.level(fs);
            String word = sl ? "¡Despierta!" : "Atento".equals(level) ? "Despierto" : level;
            String hint = res.why.isEmpty() ? "Sin señales de cansancio." : "Por " + String.join(" y ", res.why) + ".";
            out.put("fatigue", new Object[] {state, pill, word, hint, 1 - fs / 100});
        } else if ("esp".equals(s.source)) {
            out.put("fatigue", new Object[] {"off", "Sin datos", "–", "Los sensores no pueden ver tus ojos.", null});
        }
        String lab = (String) p.get("moodLabel");
        if (res.moodCalib > 0) {
            out.put("mood", new Object[] {"off", "Aprendiendo", "Calibrando",
                "Pon cara normal, sin gestos, " + res.moodCalib + " s.", null});
        } else if (lab != null) {
            Mood m = Mood.byKey(lab);
            boolean tense = "tense".equals(lab);
            String pill = tense ? "Atención" : "low".equals(lab) ? "Ánimo bajo" : "Bien";
            Number val = (Number) p.get("moodValence");
            out.put("mood", new Object[] {tense || "low".equals(lab) ? "warn" : "ok", pill, m.title,
                m.description + (tense ? waitText("mood") : ""), val.doubleValue() / 100});
        } else if ("esp".equals(s.source)) {
            out.put("mood", new Object[] {"off", "Sin datos", "–", "Los sensores no pueden ver tu cara.", null});
        } else if (res.away) {
            out.put("mood", new Object[] {"off", "Sin datos", "–", "No te vemos.", null});
        }
        return out;
    }

    /** Frase de estado: {tono, icono, título, explicación}. */
    private String[] overall(Map<String, Object[]> cs) {
        Session ses = w.session;
        Settings s = w.s;
        if (ses == null) {
            return new String[] {"idle", "▶", "Listo para empezar", "Pulsa «Empezar sesión» y trabaja con "
                + "normalidad. Fokus te avisará solo cuando algo necesite tu atención."};
        }
        if (ses.paused) {
            return new String[] {"idle", "❚❚", "Sesión en pausa", "No medimos ni avisamos. Pulsa «Seguir» cuando "
                + "vuelvas."};
        }
        TickResult res = w.lastRes;
        if (res == null) {
            return new String[] {"idle", "▶", "Empezando…", "En un segundo verás cómo vas."};
        }
        Map<String, Object> p = res.payload;
        if (res.away) {
            return new String[] {"idle", "○", "No estás en tu sitio", "Contamos este rato como pausa. Al volver "
                + "seguimos donde lo dejaste."};
        }
        Double ec = (Double) p.get("eyesClosedSec");
        if (ec != null && ec >= s.sleepS) {
            return new String[] {"bad", "☾", AlertType.SLEEP.message, AlertType.SLEEP.advice};
        }
        if ("break".equals(ses.pomo.phase)) {
            return new String[] {"info", "☕", "Estás en tu descanso", "Aléjate de la pantalla y mueve el cuerpo. "
                + "Te avisamos cuando toque volver."};
        }
        List<String> bad = new ArrayList<String>();
        for (String k : new String[] {"fatigue", "post", "head", "dist", "light"}) {
            String st = (String) cs.get(k)[0];
            if ("warn".equals(st) || "bad".equals(st)) {
                bad.add(k);
            }
        }
        RuleEngine.State ms = ses.rules.state("mood");
        double t = MainWindow.clock();
        if ("tense".equals(p.get("moodLabel")) && ms != null && ms.last != null && t - ms.last < 120) {
            bad.add("mood");   // solo tras el aviso: el gesto tenso por sí solo no tapa lo demás
        }
        if (!bad.isEmpty()) {
            String k = bad.get(0);
            RuleEngine.State st = ses.rules.state(k);
            boolean recent = st != null && st.last != null && t - st.last < 60;
            String tone = "bad".equals(cs.get(k)[0]) || recent ? "bad" : "warn";
            String title = AlertType.byKey(k).message;
            String desc = AlertType.byKey(k).advice;
            if ("head".equals(k) && res.head != null && "tilt".equals(res.head.key)) {
                title = "Tienes la cabeza ladeada";
                desc = "Endereza el cuello y mira la pantalla de frente.";
            }
            if (bad.size() > 1) {
                List<String> others = new ArrayList<String>();
                for (String o : bad.subList(1, bad.size())) {
                    others.add(AlertType.byKey(o).title.toLowerCase());
                }
                desc += " También revisa: " + String.join(" y ", others) + ".";
            }
            return new String[] {tone, "!", title, desc};
        }
        Reading r = w.lastReading;
        boolean calib = r != null && r.fatigue != null && r.fatigue.calibLeft > 0;
        String lab = (String) p.get("moodLabel");
        String mood = "low".equals(lab) ? " Se te ve algo desanimado: quizá te venga bien una pausa corta."
                : lab != null ? " Se te ve " + Mood.byKey(lab).title.toLowerCase() + "." : "";
        return new String[] {"ok", "✓", "Todo en orden", "Buena distancia, buena luz, buena postura y la cabeza de "
            + "frente. Sigue así." + mood + (calib ? " Estamos aprendiendo cómo son tus ojos (" + r.fatigue.calibLeft
            + " s)." : "")};
    }

    void render() {
        Session ses = w.session;
        Settings s = w.s;
        banner.setVisible(!s.welcomed);
        banner.setManaged(!s.welcomed);
        Map<String, Object[]> cs = checks();
        String[] o = overall(cs);
        List<String> meta = new ArrayList<String>();
        if (ses != null) {
            meta.add("Sesión de " + Fmt.dur(ses.sec));
            meta.add("En tu sitio el " + Math.round(ses.presentS * 100.0 / Math.max(1, ses.sec)) + " % del tiempo");
            meta.add("cam".equals(s.source) ? "● Cámara activa · nada sale de tu equipo"
                    : Texts.SOURCE_TITLES.get(s.source));
            if (w.dndUntil > MainWindow.clock()) {
                meta.add("Avisos silenciados");
            }
        }
        hero.set(o[0], o[1], o[2], o[3], String.join("     ", meta));
        for (Map.Entry<String, Widgets.CheckTile> e : tiles.entrySet()) {
            Object[] c = cs.get(e.getKey());
            e.getValue().set((String) c[0], (String) c[1], (String) c[2], (String) c[3], (Double) c[4]);
        }
        Map<String, Object> p = ses != null && w.lastRes != null ? w.lastRes.payload : null;
        Widgets.CheckTile head = tiles.get("head");
        if (p != null && p.get("headYawDeg") != null) {
            String color = "ok".equals(cs.get("head")[0]) ? Ui.TEAL : Ui.AMBER;
            head.compass.set((Double) p.get("headYawDeg"), (Double) p.get("headPitchDeg"),
                    (Double) p.get("headRollDeg"), color, s.headMax);
        } else {
            head.compass.set(null, null, null, Ui.MUTE, s.headMax);
        }
        String lab = p == null ? null : (String) p.get("moodLabel");
        tiles.get("mood").face.set(lab, lab == null ? Ui.MUTE : Mood.byKey(lab).color);

        boolean on = ses != null;
        toggleBtn.setText(on ? "Terminar sesión" : "Empezar sesión");
        toggleBtn.getStyleClass().remove("primary");
        if (!on) {
            toggleBtn.getStyleClass().add("primary");
        }
        pauseBtn.setVisible(on);
        pauseBtn.setText(on && ses.paused ? "Seguir" : "Pausar");

        boolean demoOn = !"cam".equals(s.source);
        demo.setVisible(demoOn);
        demo.setManaged(demoOn);
        demoNote.setText("esp".equals(s.source)
                ? "Simulas los sensores ESP32 (distancia, luz y postura). No ven la cabeza, los ojos ni la cara."
                : "Pulsa una situación y mira cómo cambian las comprobaciones y los avisos.");
        camCard.setVisible(!demoOn);
        camCard.setManaged(!demoOn);

        renderPomo();
        renderAlerts();
        renderCamera();
        renderTech(p);
    }

    void renderPomo() {
        Session ses = w.session;
        Settings s = w.s;
        int tot;
        int left;
        boolean brk;
        if (ses != null) {
            tot = ses.pomo.total();
            left = ses.pomo.left;
            brk = "break".equals(ses.pomo.phase);
        } else {
            tot = s.pomoMin * 60;
            left = tot;
            brk = false;
        }
        ring.set(left / (double) Math.max(1, tot), Fmt.mmss(left), brk ? "Descanso" : "Concentración",
                brk ? Ui.VIOLET : Ui.TEAL);
        String at = LocalDateTime.now().plusSeconds(left).format(Fmt.HM);
        if (ses == null) {
            pomoNext.setText("Cuando empieces, te diremos cuándo toca descansar (" + s.pomoMin
                    + " min de concentración y " + s.breakMin + " de descanso).");
        } else {
            pomoNext.setText(brk ? "Vuelta a la concentración a las " + at + "." : "Próximo descanso a las " + at + ".");
        }
        skipBtn.setDisable(ses == null);
        skipBtn.setText(brk ? "Volver ya" : "Descansar ahora");
    }

    void renderAlerts() {
        alertList.getChildren().clear();
        Session ses = w.session;
        double t = MainWindow.clock();
        int shown = 0;
        if (ses != null) {
            for (final Object[] a : ses.alerts) {
                if (w.acked.contains(a)) {
                    continue;
                }
                final String k = (String) a[0];
                AlertType type = AlertType.byKey(k);
                LocalDateTime at = (LocalDateTime) a[1];
                HBox row = Widgets.alertRow(type.color, type.message, type.advice, at.format(Fmt.HM));
                Button ok = Ui.button("Entendido", "ghost", e -> w.ack(a));
                VBox actions = new VBox(2, ok);
                actions.setAlignment(Pos.TOP_RIGHT);
                if (!"sleep".equals(k) && !"brk".equals(k)) {
                    boolean muted = ses.rules.isMuted(k, t) && w.dndUntil <= t;
                    Button mute = Ui.button(muted ? "Silenciado" : "Silenciar 15 min", "ghost", e -> w.mute(k));
                    mute.setDisable(muted);
                    actions.getChildren().add(mute);
                }
                row.getChildren().add(actions);
                alertList.getChildren().add(row);
                if (++shown == 5) {
                    break;
                }
            }
        }
        if (shown == 0) {
            alertList.getChildren().add(Ui.wrap(ses != null ? "Nada que atender. Te avisaremos si algo cambia."
                    : "Aquí verás los avisos de la sesión.", "muted"));
        }
        dndBtn.setText(w.dndUntil > t ? "Reactivar avisos" : "No molestar 30 min");
    }

    void renderCamera() {
        camStatus.setText(w.camStatus);
        Map<String, Object> p = w.session != null && w.lastRes != null ? w.lastRes.payload : null;
        String[] keys = {"yaw", "pitch", "roll", "cam"};
        String[] src = {"headYawDeg", "headPitchDeg", "headRollDeg", "headToCameraDeg"};
        for (int i = 0; i < keys.length; i++) {
            Label box = angles.get(keys[i]);
            Object v = p == null ? null : p.get(src[i]);
            box.setText(box.getUserData() + "\n" + (v == null ? "–" : Math.round(((Number) v).doubleValue()) + "°"));
        }
        Reading r = w.lastReading;
        String txt = "";
        if (w.cam != null && r != null && p != null) {
            if (!r.present) {
                txt = "No vemos tu cara: cuenta como ausencia.";
            } else if (p.get("perclos") != null) {
                txt = "Ojos: " + num(p.get("blinkRate")) + " parpadeos/min de " + num(p.get("blinkMs"))
                        + " ms · párpados cerrados " + num(p.get("perclos")) + " % del último minuto · "
                        + p.get("yawns5m") + " bostezos · " + p.get("nods5m") + " cabezadas";
                if (r.fatigue != null && r.fatigue.valid < 0.6) {
                    txt += " · miras fuera de la pantalla: esos momentos no cuentan";
                }
            }
        }
        camInfo.setText(txt);
    }

    private static String num(Object o) {
        return o == null ? "–" : String.valueOf(Math.round(((Number) o).doubleValue()));
    }

    private void renderTech(Map<String, Object> p) {
        Session ses = w.session;
        distSeries.getData().clear();
        limitSeries.getData().clear();
        limitSeries.getData().add(new XYChart.Data<Number, Number>(0, w.s.minDist));
        limitSeries.getData().add(new XYChart.Data<Number, Number>(180, w.s.minDist));
        if (ses != null) {
            int i = 180 - ses.series.size();
            for (Double v : ses.series) {
                if (v != null) {
                    distSeries.getData().add(new XYChart.Data<Number, Number>(i, Math.max(20, Math.min(110, v))));
                }
                i++;
            }
        }
        if (p != null) {
            payload.setText("POST /api/v1/readings\n" + Json.pretty(p));
        }
    }
}
