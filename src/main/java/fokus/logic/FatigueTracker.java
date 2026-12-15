// Código generado con IA a partir de desktop/fokus/fatigue.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import fokus.model.FatigueReading;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Iterator;
import java.util.List;

/**
 * Detección de cansancio a partir de párpados, boca y pose de la cabeza.
 *
 * <ol>
 *   <li>Línea base personal: los primeros segundos mirando la pantalla con normalidad.</li>
 *   <li>El cierre del ojo se mide respecto a esa base (gafas u ojos rasgados no cuentan como cerrados).</li>
 *   <li>Se descartan los fotogramas con la cabeza girada o mirando al teclado.</li>
 *   <li>Señales: PERCLOS, parpadeos lentos, duración del parpadeo, microsueños, bostezos y cabezadas.</li>
 * </ol>
 */
public class FatigueTracker {
    public static final double CAL_S = 30.0;
    static final double WINDOW_S = 60.0;
    static final double LONG_WINDOW_S = 300.0;

    private final double calS;
    private Double t0;
    private List<EyeSample> cal;
    private Double baseLid;
    private double baseEar;
    private double basePitch;
    private double baseYaw;
    private boolean hasBase;
    /** (t, dt, válido, ojos ≥75 % cerrados). */
    private List<double[]> hist;
    /** (t, duración). */
    private List<double[]> blinks;
    private List<Double> yawns;
    private List<Double> nods;
    private List<Double> micro;
    private Double closedSince;
    private Double jawSince;
    private boolean jawCounted;
    private Double last;
    private Double nodStart;

    public FatigueTracker() {
        this(CAL_S);
    }

    public FatigueTracker(double calS) {
        this.calS = calS;
        reset();
    }

    public final void reset() {
        t0 = null;
        cal = new ArrayList<EyeSample>();
        hasBase = false;
        hist = new ArrayList<double[]>();
        blinks = new ArrayList<double[]>();
        yawns = new ArrayList<Double>();
        nods = new ArrayList<Double>();
        micro = new ArrayList<Double>();
        closedSince = null;
        jawSince = null;
        jawCounted = false;
        last = null;
        nodStart = null;
    }

    public void lostFace() {
        closedSince = null;
        jawSince = null;
        last = null;
        nodStart = null;
    }

    private double closure(EyeSample s) {
        if (baseLid != null && s.lid != null) {
            return clamp01((s.lid - baseLid) / Math.max(0.2, 1 - baseLid));
        }
        return clamp01((baseEar - s.ear) / (baseEar * 0.8));
    }

    public void feed(EyeSample s, double t) {
        double dt = last != null ? Math.min(0.25, t - last) : 0.125;
        last = t;
        if (!hasBase) {
            if (t0 == null) {
                t0 = t;
            }
            cal.add(s);
            if (t - t0 >= calS && cal.size() >= 20) {
                List<Double> lids = new ArrayList<Double>();
                List<Double> ears = new ArrayList<Double>();
                List<Double> pitches = new ArrayList<Double>();
                List<Double> yaws = new ArrayList<Double>();
                for (EyeSample x : cal) {
                    if (x.lid != null) {
                        lids.add(x.lid);
                    }
                    ears.add(x.ear);
                    pitches.add(x.pitch);
                    yaws.add(x.yaw);
                }
                baseLid = cal.get(0).lid == null || lids.isEmpty() ? null : median(lids);
                baseEar = median(ears);
                basePitch = median(pitches);
                baseYaw = median(yaws);
                hasBase = true;
                cal = new ArrayList<EyeSample>();
            }
            return;
        }

        double dp = Math.abs(s.pitch - basePitch);
        double dy = Math.abs(s.yaw - baseYaw);
        boolean valid = dp < 15 && dy < 25;
        double clo = closure(s);

        hist.add(new double[] {t, dt, valid ? 1 : 0, valid && clo >= 0.75 ? 1 : 0});
        while (!hist.isEmpty() && hist.get(0)[0] < t - WINDOW_S) {
            hist.remove(0);
        }

        // parpadeo / microsueño: el cierre solo puede empezar mirando a la pantalla
        if (clo >= 0.55 && (valid || closedSince != null)) {
            if (closedSince == null) {
                closedSince = t;
            }
        } else if (closedSince != null) {
            double d = t - closedSince;
            if (d >= 0.06 && d <= 4) {
                blinks.add(new double[] {t, d});
            }
            if (d >= 0.5 && d <= 4) {
                micro.add(t);
            }
            closedSince = null;
        }

        // bostezo: boca muy abierta 1,5 s o más
        if (s.jaw > 0.55) {
            if (jawSince == null) {
                jawSince = t;
                jawCounted = false;
            }
            if (!jawCounted && t - jawSince >= 1.5) {
                yawns.add(t);
                jawCounted = true;
            }
        } else {
            jawSince = null;
        }

        // cabezada: ojos ya cerrados ≥0,3 s, la cabeza cae >12° y vuelve en ≤4 s
        if (nodStart == null) {
            if (dp > 12 && closedSince != null && t - closedSince >= 0.3) {
                nodStart = t;
            }
        } else if (dp < 6) {
            if (t - nodStart <= 4) {
                nods.add(t);
            }
            nodStart = null;
        } else if (t - nodStart > 4) {
            nodStart = null;
        }

        Iterator<double[]> it = blinks.iterator();
        while (it.hasNext()) {
            if (it.next()[0] <= t - WINDOW_S) {
                it.remove();
            }
        }
        prune(yawns, t - LONG_WINDOW_S);
        prune(nods, t - LONG_WINDOW_S);
        prune(micro, t - LONG_WINDOW_S);
    }

    public FatigueReading reading(double t) {
        if (!hasBase) {
            double left = calS - (t0 == null ? 0 : t - t0);
            return FatigueReading.calibrating(Math.max(1, (int) (left + 0.999)));
        }
        double tv = 0;
        double tc = 0;
        double ta = 0;
        for (double[] h : hist) {
            ta += h[1];
            if (h[2] > 0) {
                tv += h[1];
                if (h[3] > 0) {
                    tc += h[1];
                }
            }
        }
        double span = hist.isEmpty() ? WINDOW_S : Math.min(WINDOW_S, Math.max(10.0, t - hist.get(0)[0]));
        FatigueReading f = new FatigueReading();
        f.calibLeft = 0;
        f.closedFor = closedSince == null ? 0.0 : t - closedSince;
        f.perclos = tv > 3 ? tc / tv * 100 : 0.0;
        f.blinkRate = blinks.size() * 60 / span;
        double sum = 0;
        int longs = 0;
        for (double[] b : blinks) {
            sum += Math.min(b[1], 1.5);
            if (b[1] >= 0.3) {
                longs++;
            }
        }
        f.blinkMs = blinks.isEmpty() ? 0.0 : sum / blinks.size() * 1000;
        f.longBlinks = longs * 60 / span;
        f.micro = count(micro, t - LONG_WINDOW_S);
        f.yawns = count(yawns, t - LONG_WINDOW_S);
        f.nods = count(nods, t - LONG_WINDOW_S);
        f.valid = ta > 0 ? tv / ta : 1.0;
        return f;
    }

    private static void prune(List<Double> xs, double after) {
        Iterator<Double> it = xs.iterator();
        while (it.hasNext()) {
            if (it.next() <= after) {
                it.remove();
            }
        }
    }

    private static int count(List<Double> xs, double after) {
        int n = 0;
        for (double x : xs) {
            if (x > after) {
                n++;
            }
        }
        return n;
    }

    static double clamp01(double v) {
        return Math.max(0.0, Math.min(1.0, v));
    }

    static double median(List<Double> xs) {
        List<Double> s = new ArrayList<Double>(xs);
        Collections.sort(s);
        int n = s.size();
        return n % 2 == 1 ? s.get(n / 2) : (s.get(n / 2 - 1) + s.get(n / 2)) / 2;
    }
}
