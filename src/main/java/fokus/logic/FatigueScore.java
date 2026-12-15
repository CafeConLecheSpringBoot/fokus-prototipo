// Código generado con IA a partir de desktop/fokus/fatigue.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import fokus.model.FatigueReading;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/** Puntuación de cansancio 0-100 y los dos motivos que más pesan. */
public final class FatigueScore {
    public final double score;
    public final List<String> why;

    private FatigueScore(double score, List<String> why) {
        this.score = score;
        this.why = why;
    }

    public static FatigueScore of(FatigueReading f, double onTaskMin) {
        final List<Object[]> parts = new ArrayList<Object[]>();
        parts.add(new Object[] {"PERCLOS " + Math.round(f.perclos) + " %",
            30 * FatigueTracker.clamp01((f.perclos - 4) / 21)});
        parts.add(new Object[] {"parpadeos lentos", 20 * FatigueTracker.clamp01(f.longBlinks / 6)});
        parts.add(new Object[] {"parpadeo de " + Math.round(f.blinkMs) + " ms",
            10 * FatigueTracker.clamp01((f.blinkMs - 180) / 240)});
        parts.add(new Object[] {plural(f.yawns, "bostezo", "bostezos"), 15 * FatigueTracker.clamp01(f.yawns / 3.0)});
        parts.add(new Object[] {plural(f.micro, "microsueño", "microsueños"),
            10 * FatigueTracker.clamp01(f.micro / 2.0)});
        parts.add(new Object[] {plural(f.nods, "cabezada", "cabezadas"), 10 * FatigueTracker.clamp01(f.nods)});
        parts.add(new Object[] {Math.round(onTaskMin) + " min sin parar",
            5 * FatigueTracker.clamp01((onTaskMin - 60) / 60)});

        double score = 0;
        for (Object[] p : parts) {
            score += (Double) p[1];
        }
        List<Object[]> sorted = new ArrayList<Object[]>(parts);
        Collections.sort(sorted, new Comparator<Object[]>() {
            @Override
            public int compare(Object[] a, Object[] b) {
                return Double.compare((Double) b[1], (Double) a[1]);
            }
        });
        List<String> why = new ArrayList<String>();
        for (Object[] p : sorted) {
            if ((Double) p[1] >= 3 && why.size() < 2) {
                why.add((String) p[0]);
            }
        }
        return new FatigueScore(score, why);
    }

    public static String level(double score) {
        if (score < 30) {
            return "Atento";
        }
        if (score < 50) {
            return "Algo cansado";
        }
        if (score < 70) {
            return "Cansado";
        }
        return "Muy cansado";
    }

    private static String plural(int n, String one, String many) {
        return n + " " + (n == 1 ? one : many);
    }
}
