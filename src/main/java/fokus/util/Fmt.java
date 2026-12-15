// Código generado con IA a partir de desktop/fokus/ui/main_window.py (v0.3.1). Revisar antes de entregar.
package fokus.util;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

/** Formatos de tiempo y números para la interfaz y el CSV. */
public final class Fmt {
    public static final DateTimeFormatter ISO = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss");
    public static final DateTimeFormatter HM = DateTimeFormatter.ofPattern("HH:mm");

    private Fmt() {
    }

    /** 125 → "02:05". */
    public static String mmss(double s) {
        int t = (int) Math.max(0, Math.round(s));
        return String.format("%02d:%02d", t / 60, t % 60);
    }

    /** Duración legible: "45 s", "12 min", "1 h 05 min". */
    public static String dur(double sec) {
        int s = (int) Math.round(sec);
        if (s < 60) {
            return s + " s";
        }
        int m = s / 60;
        if (m < 60) {
            return m + " min";
        }
        return String.format("%d h %02d min", m / 60, m % 60);
    }

    public static String iso(LocalDateTime t) {
        return t.withNano(0).format(ISO);
    }

    public static LocalDateTime parseIso(String s) {
        return LocalDateTime.parse(s.length() > 19 ? s.substring(0, 19) : s, ISO);
    }

    /** Redondea a un decimal; null se queda en null. */
    public static Double round1(Double v) {
        return v == null ? null : Math.round(v * 10) / 10.0;
    }

    /** Número sin decimales innecesarios: 60.0 → "60", 1.5 → "1.5". */
    public static String num(double v) {
        return v == Math.rint(v) ? String.valueOf((long) v) : String.valueOf(v);
    }
}
