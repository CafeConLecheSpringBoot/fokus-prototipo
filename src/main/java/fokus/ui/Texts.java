// Código generado con IA a partir de desktop/fokus/ui/main_window.py (v0.3.1). Revisar antes de entregar.
package fokus.ui;

import java.util.HashMap;
import java.util.Map;

/** Textos de ayuda, consejos y escenarios del modo demostración. */
final class Texts {
    private Texts() {
    }

    static final String[] CHECKS = {"dist", "light", "post", "head", "fatigue", "mood"};

    static final Map<String, String> HELP = new HashMap<String, String>();
    static final Map<String, String> TIPS = new HashMap<String, String>();

    static {
        HELP.put("dist", "Medimos la separación entre tus pupilas: cuanto más grandes se ven, más cerca estás. "
                + "Calibrar con un metro la hace más exacta.");
        HELP.put("light", "Cuánta luz te llega a la cara, de 0 a 100, según la imagen de la cámara. No son lux: "
                + "la cámara se ajusta sola, así que solo baja cuando de verdad falta luz o la tienes detrás.");
        HELP.put("post", "Comparamos la posición de tu cabeza con la que tenías al calibrar: si baja, se adelanta "
                + "o se inclina, la postura empeora.");
        HELP.put("head", "Calculamos hacia dónde apunta tu cara: giro, mirar arriba o abajo y ladeo. Avisamos si "
                + "la mantienes girada un rato, porque fuerza el cuello.");
        HELP.put("fatigue", "Aprendemos cómo son tus ojos abiertos y vigilamos párpados pesados, parpadeos lentos, "
                + "bostezos y cabezadas.");
        HELP.put("mood", "Leemos gestos de tu cara (sonrisa, ceño, labios apretados, comisuras, cejas) comparados "
                + "con tu cara en reposo. Es una estimación, no un diagnóstico, y solo se guardan números.");

        TIPS.put("dist", "Aleja la pantalla o el portátil: con el brazo estirado deberías tocarla con la punta de "
                + "los dedos.");
        TIPS.put("light", "Trabaja con una luz encendida detrás o al lado de la pantalla, no a tu espalda.");
        TIPS.put("post", "Sube la pantalla a la altura de los ojos y apoya los pies en el suelo.");
        TIPS.put("head", "Coloca la pantalla justo delante de ti. Si usas dos monitores, el principal debe quedar "
                + "centrado.");
        TIPS.put("sleep", "Si te cuesta mantener los ojos abiertos, para: un descanso corto rinde más que forzarte.");
        TIPS.put("fatigue", "Haz pausas cortas cada hora y bebe agua.");
        TIPS.put("mood", "Cuando notes el ceño fruncido, suelta los hombros y respira hondo. Una pausa corta "
                + "también ayuda.");
    }

    /** Escenarios del modo demostración: clave, texto del botón y si se queda pulsado. */
    static final Object[][] SCENARIOS = {
        {"ok", "Todo bien", false}, {"near", "Muy cerca", false}, {"dark", "Poca luz", false},
        {"slouch", "Encorvado", false}, {"side", "Miro a un lado", false}, {"tilt", "Cabeza ladeada", false},
        {"away", "Me levanto", true}, {"drowsy", "Con sueño", true}, {"sleep", "Cierro los ojos", true},
        {"yawn", "Bostezo", false}, {"nod", "Cabezada", false},
        {"m_happy", "Sonrío", true}, {"m_focus", "Me concentro", true}, {"m_tense", "Me agobio", true},
        {"m_low", "Desanimado", true}, {"m_surprise", "Sorprendido", true},
    };

    /** Opciones avanzadas: clave, nombre, ayuda, mínimo, máximo y paso. */
    static final Object[][] FIELDS = {
        {"min_dist", "Distancia mínima", "En centímetros. Por debajo te avisamos.", 30, 120, 1.0},
        {"min_light", "Luz mínima", "Nivel de 0 a 100 en la imagen de la cámara.", 0, 100, 1.0},
        {"pos_min", "Postura mínima", "Puntuación de 0 a 100 respecto a tu calibración.", 0, 100, 1.0},
        {"head_max", "Giro de cabeza máximo", "Grados hacia un lado antes de avisar.", 10, 60, 1.0},
        {"persist_s", "Espera antes de avisar", "Segundos que debe durar un problema.", 1, 60, 1.0},
        {"cooldown_s", "Tiempo entre avisos", "Segundos mínimos entre dos avisos del mismo tipo.", 5, 600, 1.0},
        {"sleep_s", "Ojos cerrados", "Segundos seguidos para el aviso de sueño.", 1, 10, 0.5},
        {"fat_max", "Nivel de cansancio para avisar", "De 0 a 100. Más bajo, avisa antes.", 20, 100, 1.0},
        {"away_s", "Ausencia", "Segundos sin verte para contar que te has ido.", 5, 300, 1.0},
        {"pomo_min", "Concentración", "Minutos de cada bloque.", 1, 120, 1.0},
        {"break_min", "Descanso", "Minutos de cada pausa.", 1, 30, 1.0},
    };

    static final String[] SOURCES = {"cam", "sim", "esp"};
    static final Map<String, String> SOURCE_TITLES = new HashMap<String, String>();
    static final Map<String, String> SOURCE_HELP = new HashMap<String, String>();
    static final Map<String, String> SOURCE_MODES = new HashMap<String, String>();
    static final Map<String, String> SOURCE_SHORT = new HashMap<String, String>();

    static {
        SOURCE_TITLES.put("cam", "Con mi cámara");
        SOURCE_TITLES.put("sim", "Modo demostración");
        SOURCE_TITLES.put("esp", "Sensores ESP32");
        SOURCE_HELP.put("cam", "Recomendado. Mide distancia, luz, postura, cabeza, cansancio y ánimo con la webcam.");
        SOURCE_HELP.put("sim", "Sin cámara. Simulas situaciones para ver cómo funciona.");
        SOURCE_HELP.put("esp", "Distancia, luz y postura con sensores (aquí, simulados). No ve la cabeza ni los ojos.");
        SOURCE_MODES.put("cam", "WEBCAM");
        SOURCE_MODES.put("sim", "SIMULATED");
        SOURCE_MODES.put("esp", "ESP32");
        SOURCE_SHORT.put("WEBCAM", "Cámara");
        SOURCE_SHORT.put("SIMULATED", "Demostración");
        SOURCE_SHORT.put("ESP32", "Sensores");
    }

    static final String[] WEEKDAYS = {"lun", "mar", "mié", "jue", "vie", "sáb", "dom"};
    static final String[] WEEKDAYS_LONG = {"lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"};
}
