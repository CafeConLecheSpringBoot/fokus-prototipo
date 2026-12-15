// Código generado con IA a partir de desktop/fokus/ui/widgets.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import fokus.model.Mood;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.canvas.Canvas;
import javafx.scene.canvas.GraphicsContext;
import javafx.scene.control.Label;
import javafx.scene.control.ProgressBar;
import javafx.scene.control.Tooltip;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.Region;
import javafx.scene.layout.StackPane;
import javafx.scene.layout.VBox;
import javafx.scene.paint.Color;
import javafx.scene.shape.ArcType;
import javafx.scene.shape.StrokeLineCap;
import javafx.scene.text.Font;
import javafx.scene.text.FontWeight;
import javafx.scene.text.TextAlignment;

import java.util.List;

/** Piezas de la interfaz: tarjeta de estado, comprobaciones y dibujos hechos a mano. */
final class Widgets {
    private Widgets() {
    }

    /** Tarjeta grande de estado: icono, frase principal, explicación y datos de la sesión. */
    static class Hero extends HBox {
        private final Label glyph = new Label();
        private final StackPane glyphBox = new StackPane(glyph);
        private final Label title = Ui.label("", "big");
        private final Label desc = Ui.wrap("", "");
        private final Label meta = Ui.wrap("", "muted");

        Hero() {
            getStyleClass().addAll("hero", "hero-idle");
            glyph.getStyleClass().add("glyph");
            glyphBox.setMinSize(56, 56);
            glyphBox.setMaxSize(56, 56);
            VBox text = new VBox(4, title, desc, meta);
            HBox.setHgrow(text, Priority.ALWAYS);
            setAlignment(Pos.CENTER_LEFT);
            getChildren().addAll(glyphBox, text);
        }

        void set(String tone, String g, String t, String d, String m) {
            Ui.setState(this, "hero", tone);
            glyph.setText(g);
            glyphBox.setStyle("-fx-background-color: " + Ui.toneColor(tone) + "; -fx-background-radius: 28;");
            title.setText(t);
            desc.setText(d);
            meta.setText(m);
        }
    }

    /** Una comprobación: nombre, estado, valor, explicación y barra. */
    static class CheckTile extends VBox {
        final Label pill = Ui.label("Sin datos", "pill");
        final Label value = Ui.label("–", "value");
        final Label hint = Ui.wrap("", "muted");
        final ProgressBar bar = new ProgressBar(0);
        final HeadCompass compass;
        final MoodFace face;

        CheckTile(String name, String help, boolean withCompass, boolean withFace) {
            getStyleClass().add("card");
            setSpacing(8);
            Label n = Ui.label(name, "h2");
            Label how = Ui.label("ⓘ", "muted");
            Tooltip tip = new Tooltip(help);
            tip.setWrapText(true);
            tip.setMaxWidth(320);
            Tooltip.install(how, tip);
            HBox top = Ui.row(8, n, how, Ui.spacer(), pill);
            bar.setMaxWidth(Double.MAX_VALUE);
            compass = withCompass ? new HeadCompass() : null;
            face = withFace ? new MoodFace() : null;
            HBox mid = Ui.row(10, value);
            if (compass != null) {
                mid.getChildren().addAll(Ui.spacer(), compass);
            }
            if (face != null) {
                mid.getChildren().addAll(Ui.spacer(), face);
            }
            getChildren().addAll(top, mid, hint, bar);
            setMinHeight(170);
            HBox.setHgrow(this, Priority.ALWAYS);
        }

        void set(String state, String pillText, String val, String h, Double frac) {
            pill.setText(pillText);
            Ui.setState(pill, "pill", "off".equals(state) ? null : state);
            value.setText(val);
            hint.setText(h);
            bar.setProgress(frac == null ? 0 : Math.max(0, Math.min(1, frac)));
            Ui.setState(bar, "bar", frac == null ? "off" : "ok".equals(state) ? null : state);
        }
    }

    /** Anillo del Pomodoro. */
    static class Ring extends Canvas {
        Ring() {
            super(132, 132);
        }

        void set(double frac, String text, String sub, String color) {
            GraphicsContext g = getGraphicsContext2D();
            double w = getWidth();
            g.clearRect(0, 0, w, w);
            g.setLineWidth(10);
            g.setLineCap(StrokeLineCap.ROUND);
            g.setStroke(Ui.c(Ui.LINE));
            g.strokeOval(10, 10, w - 20, w - 20);
            g.setStroke(Ui.c(color));
            g.strokeArc(10, 10, w - 20, w - 20, 90, -360 * Math.max(0, Math.min(1, frac)), ArcType.OPEN);
            g.setTextAlign(TextAlignment.CENTER);
            g.setFill(Ui.c(Ui.INK));
            g.setFont(Font.font("Segoe UI", FontWeight.BOLD, 24));
            g.fillText(text, w / 2, w / 2 + 4);
            g.setFill(Ui.c(Ui.MUTE));
            g.setFont(Font.font("Segoe UI", FontWeight.BOLD, 11));
            g.fillText(sub, w / 2, w / 2 + 24);
        }
    }

    /** Brújula de la cabeza: el punto se mueve con el giro (x) y la inclinación (y); la línea, con el ladeo. */
    static class HeadCompass extends Canvas {
        HeadCompass() {
            super(64, 64);
            set(null, null, null, Ui.MUTE, 25);
        }

        void set(Double yaw, Double pitch, Double roll, String color, double limit) {
            GraphicsContext g = getGraphicsContext2D();
            double w = getWidth();
            double c = w / 2;
            double r = c - 4;
            g.clearRect(0, 0, w, w);
            g.setFill(Ui.c("#eef3f7"));
            g.fillOval(c - r, c - r, 2 * r, 2 * r);
            double lr = r * 0.62;
            g.setStroke(Ui.c(Ui.LINE));
            g.setLineWidth(1);
            g.strokeOval(c - lr, c - lr, 2 * lr, 2 * lr);
            if (yaw == null || pitch == null || roll == null) {
                return;
            }
            double scale = lr / Math.max(1, limit);
            double x = c - Math.max(-r, Math.min(r, yaw * scale));
            double y = c + Math.max(-r, Math.min(r, pitch * scale));
            double a = Math.toRadians(roll);
            g.setStroke(Ui.c(color));
            g.setLineWidth(2);
            g.strokeLine(x - 12 * Math.cos(a), y + 12 * Math.sin(a), x + 12 * Math.cos(a), y - 12 * Math.sin(a));
            g.setFill(Ui.c(color));
            g.fillOval(x - 6, y - 6, 12, 12);
        }
    }

    /** Carita que cambia con el estado de ánimo. */
    static class MoodFace extends Canvas {
        MoodFace() {
            super(56, 56);
            set(null, Ui.MUTE);
        }

        void set(String mood, String color) {
            GraphicsContext g = getGraphicsContext2D();
            double w = getWidth();
            g.clearRect(0, 0, w, w);
            Color col = Ui.c(color);
            g.setFill(col.deriveColor(0, 1, 1, 0.15));
            g.fillOval(3, 3, w - 6, w - 6);
            g.setStroke(col);
            g.setLineWidth(2);
            g.strokeOval(3, 3, w - 6, w - 6);
            g.setFill(col);
            boolean wide = "surprise".equals(mood);
            double eye = wide ? 7 : 5;
            g.fillOval(18 - eye / 2, 21 - eye / 2, eye, eye);
            g.fillOval(38 - eye / 2, 21 - eye / 2, eye, eye);
            if ("tense".equals(mood) || "focus".equals(mood)) {   // cejas fruncidas
                g.strokeLine(13, 13, 22, 16);
                g.strokeLine(43, 13, 34, 16);
            } else if ("low".equals(mood)) {
                g.strokeLine(13, 16, 22, 13);
                g.strokeLine(43, 16, 34, 13);
            }
            g.setLineWidth(2.5);
            if ("happy".equals(mood)) {
                g.strokeArc(17, 24, 22, 16, 200, 140, ArcType.OPEN);
            } else if ("low".equals(mood)) {
                g.strokeArc(18, 36, 20, 12, 20, 140, ArcType.OPEN);
            } else if ("surprise".equals(mood)) {
                g.strokeOval(24, 33, 8, 10);
            } else if ("tense".equals(mood)) {
                g.strokeLine(20, 38, 36, 38);
            } else if (mood != null) {
                g.strokeArc(20, 30, 16, 8, 210, 120, ArcType.OPEN);
            }
        }
    }

    /** Barra apilada con el reparto de ánimos de la semana. */
    static class MoodMixBar extends Canvas {
        MoodMixBar() {
            super(600, 18);
        }

        /** @param parts pares {Mood, fracción} */
        void set(List<Object[]> parts) {
            GraphicsContext g = getGraphicsContext2D();
            double w = getWidth();
            double h = getHeight();
            g.clearRect(0, 0, w, h);
            g.setFill(Ui.c("#eef3f7"));
            g.fillRoundRect(0, 0, w, h, 9, 9);
            double x = 0;
            for (Object[] p : parts) {
                double pw = w * (Double) p[1];
                g.setFill(Ui.c(((Mood) p[0]).color));
                g.fillRect(x, 0, pw, h);
                x += pw;
            }
        }
    }

    /** Fila de un aviso en la lista. */
    static HBox alertRow(String color, String title, String body, String time, Label... actions) {
        Region dot = new Region();
        dot.setMinSize(10, 10);
        dot.setMaxSize(10, 10);
        dot.setStyle("-fx-background-color: " + color + "; -fx-background-radius: 5;");
        Label t = Ui.label(title, "h2");
        t.setStyle("-fx-font-size: 14px;");
        VBox text = new VBox(2, Ui.row(8, t, Ui.label(time, "muted")), Ui.wrap(body, "muted"));
        HBox.setHgrow(text, Priority.ALWAYS);
        HBox row = new HBox(10, dot, text);
        row.setAlignment(Pos.TOP_LEFT);
        row.setPadding(new Insets(8, 0, 8, 0));
        HBox.setMargin(dot, new Insets(6, 0, 0, 0));
        return row;
    }
}
