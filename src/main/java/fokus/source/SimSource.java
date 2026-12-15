// Código generado con IA a partir de desktop/fokus/sources.py (v0.3.1). Revisar antes de entregar.
package fokus.source;

import fokus.logic.MoodLogic;
import fokus.model.FatigueReading;
import fokus.model.HeadAngles;
import fokus.model.MoodReading;
import fokus.model.Reading;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * Fuente simulada para el modo demostración y para los sensores ESP32 sin hardware.
 * Los valores se controlan desde la interfaz y llevan un poco de ruido.
 */
public class SimSource implements ReadingSource {
    /** Gesto simulado para cada ánimo (rasgos ya restada la cara en reposo). */
    private static final Map<String, Map<String, Double>> FACES = new HashMap<String, Map<String, Double>>();

    static {
        FACES.put("calm", new HashMap<String, Double>());
        FACES.put("happy", face("smile", 0.4));
        FACES.put("focus", face("bdown", 0.15));
        FACES.put("tense", face("bdown", 0.3, "press", 0.25));
        FACES.put("low", face("frown", 0.22, "binner", 0.15));
        FACES.put("surprise", face("wide", 0.3, "binner", 0.2, "bouter", 0.2));
    }

    private static Map<String, Double> face(Object... kv) {
        Map<String, Double> m = new HashMap<String, Double>();
        for (int i = 0; i < kv.length; i += 2) {
            m.put((String) kv[i], (Double) kv[i + 1]);
        }
        return m;
    }

    public final boolean esp;
    private final Random rng;
    public double d = 64.0;
    public double l = 58.0;
    public double p = 86.0;
    public double yaw = 0.0;
    public double roll = 0.0;
    public boolean away;
    public boolean drowsy;
    public Double sleepSince;
    public final List<Double> yawns = new ArrayList<Double>();
    public final List<Double> nods = new ArrayList<Double>();
    public String mood = "calm";

    public SimSource(boolean esp, Random rng) {
        this.esp = esp;
        this.rng = rng == null ? new Random() : rng;
        normal();
    }

    public final void normal() {
        away = false;
        drowsy = false;
        sleepSince = null;
        yawns.clear();
        nods.clear();
        mood = "calm";
    }

    private double j(double v, double a) {
        return v + (rng.nextDouble() - 0.5) * a;
    }

    private static void prune(List<Double> xs, double after) {
        Iterator<Double> it = xs.iterator();
        while (it.hasNext()) {
            if (it.next() <= after) {
                it.remove();
            }
        }
    }

    @Override
    public Reading read(double now) {
        Map<String, Object> flags = new LinkedHashMap<String, Object>();
        if (esp) {
            flags.put("sensors", Arrays.asList("HC-SR04", "LDR", "flex"));
        }
        flags.put("simulated", true);
        prune(yawns, now - 300);
        prune(nods, now - 300);
        double light = Math.round(j(l, 4));
        if (away) {
            flags.put("faceDetected", false);
            return new Reading(null, light, null, false, null, flags, null, null);
        }
        FatigueReading fat = null;
        if (!esp) {
            boolean dz = drowsy;
            double closed = sleepSince != null ? now - sleepSince : 0.0;
            fat = new FatigueReading();
            fat.closedFor = closed;
            fat.perclos = sleepSince != null ? Math.min(100.0, 40 + closed * 5) : Math.max(0.0, j(dz ? 20 : 4, 3));
            fat.blinkRate = Math.round(j(dz ? 9 : 15, 3));
            fat.blinkMs = j(dz ? 390 : 170, 30);
            fat.longBlinks = dz ? j(5, 1.5) : Math.max(0.0, j(0.3, 0.4));
            fat.micro = dz ? 2 : 0;
            fat.yawns = yawns.size();
            fat.nods = nods.size();
        }
        double post = Math.max(0.0, Math.min(100.0, j(p, 5)));
        HeadAngles head = null;
        if (!esp) {
            boolean nod = false;
            for (double x : nods) {
                if (x > now - 2.5) {
                    nod = true;
                }
            }
            double y = j(yaw, 2.5);
            double pitch = j(nod ? 24 : (100 - p) / 4, 2);
            head = new HeadAngles(y, pitch, j(roll, 1.5), Math.abs(y + 3), Math.abs(pitch + 8));
        }
        MoodReading moodReading = null;
        if (!esp) {
            Map<String, Double> f = FACES.containsKey(mood) ? FACES.get(mood) : FACES.get("calm");
            Map<String, Double> dd = new LinkedHashMap<String, Double>();
            for (String k : MoodLogic.FEATURES) {
                Double base = f.get(k);
                dd.put(k, Math.max(0.0, j(base == null ? 0.02 : base, 0.04)));
            }
            moodReading = new MoodReading(0, MoodLogic.scores(dd));
        }
        return new Reading(j(d, 2.4), light, post, true, fat, flags, head, moodReading);
    }

    @Override
    public void close() {
        // nada que liberar
    }
}
