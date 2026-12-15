// Código generado con IA a partir de desktop/fokus/ui/widgets.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import javafx.animation.FadeTransition;
import javafx.animation.PauseTransition;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.control.Label;
import javafx.scene.layout.VBox;
import javafx.util.Duration;

/** Avisos emergentes en la esquina inferior derecha, que desaparecen solos. */
class Toasts extends VBox {
    Toasts() {
        super(10);
        setAlignment(Pos.BOTTOM_RIGHT);
        setPadding(new Insets(20));
        setPickOnBounds(false);
        setMaxWidth(380);
    }

    void show(String title, String body, String accent, int ms) {
        Label t = Ui.label(title, "h2");
        t.setStyle("-fx-text-fill: " + accent + ";");
        VBox box = new VBox(4, t, Ui.wrap(body, "muted"));
        box.getStyleClass().add("toast");
        box.setStyle("-fx-border-color: " + accent + "; -fx-border-width: 0 0 0 0;");
        box.setMaxWidth(360);
        box.setOnMouseClicked(e -> getChildren().remove(box));
        getChildren().add(box);
        while (getChildren().size() > 4) {
            getChildren().remove(0);
        }
        PauseTransition wait = new PauseTransition(Duration.millis(ms));
        wait.setOnFinished(e -> {
            FadeTransition fade = new FadeTransition(Duration.millis(300), box);
            fade.setToValue(0);
            fade.setOnFinished(ev -> getChildren().remove(box));
            fade.play();
        });
        wait.play();
    }
}
