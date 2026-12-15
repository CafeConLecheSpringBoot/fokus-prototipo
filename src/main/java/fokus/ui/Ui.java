// Código generado con IA a partir de desktop/fokus/ui/widgets.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import javafx.event.ActionEvent;
import javafx.event.EventHandler;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.Region;
import javafx.scene.layout.VBox;
import javafx.scene.paint.Color;

/** Pequeñas ayudas para construir la interfaz y la paleta de colores. */
final class Ui {
    static final String INK = "#10263b";
    static final String MUTE = "#566b7c";
    static final String LINE = "#dde6ed";
    static final String TEAL = "#0c8f86";
    static final String AMBER = "#b86e0b";
    static final String RED = "#c43d3d";
    static final String VIOLET = "#6a4cc0";
    static final String NAVY = "#2a4a68";

    private Ui() {
    }

    static Color c(String hex) {
        return Color.web(hex);
    }

    static Label label(String text, String... styles) {
        Label l = new Label(text);
        l.getStyleClass().addAll(styles);
        return l;
    }

    static Label wrap(String text, String... styles) {
        Label l = label(text, styles);
        l.setWrapText(true);
        l.setMinHeight(Region.USE_PREF_SIZE);
        return l;
    }

    static Button button(String text, String style, EventHandler<ActionEvent> action) {
        Button b = new Button(text);
        if (style != null) {
            b.getStyleClass().add(style);
        }
        if (action != null) {
            b.setOnAction(action);
        }
        return b;
    }

    static VBox card(String style) {
        VBox v = new VBox();
        v.getStyleClass().add(style == null ? "card" : style);
        return v;
    }

    /** Botón de opción grande: título en negrita y explicación debajo en texto normal. */
    static javafx.scene.control.ToggleButton option(String title, String help) {
        Label t = new Label(title);
        t.setStyle("-fx-font-weight: bold; -fx-font-size: 14px;");
        Label h = wrap(help, "muted");
        VBox box = new VBox(3, t, h);
        javafx.scene.control.ToggleButton b = new javafx.scene.control.ToggleButton();
        b.setGraphic(box);
        b.getStyleClass().add("option");
        b.setMaxWidth(Double.MAX_VALUE);
        h.maxWidthProperty().bind(b.widthProperty().subtract(40));
        return b;
    }

    static Region spacer() {
        Region r = new Region();
        HBox.setHgrow(r, Priority.ALWAYS);
        return r;
    }

    static HBox row(double spacing, javafx.scene.Node... nodes) {
        HBox h = new HBox(spacing, nodes);
        h.setAlignment(javafx.geometry.Pos.CENTER_LEFT);
        return h;
    }

    /** Cambia la clase de estado (ok, warn, bad, off...) de un nodo con prefijo. */
    static void setState(javafx.scene.Node n, String prefix, String state) {
        n.getStyleClass().removeIf(s -> s.startsWith(prefix + "-"));
        if (state != null) {
            n.getStyleClass().add(prefix + "-" + state);
        }
    }

    static String toneColor(String tone) {
        if ("ok".equals(tone)) {
            return TEAL;
        }
        if ("warn".equals(tone)) {
            return AMBER;
        }
        if ("bad".equals(tone)) {
            return RED;
        }
        if ("info".equals(tone)) {
            return VIOLET;
        }
        if ("off".equals(tone)) {
            return MUTE;
        }
        return NAVY;
    }
}
