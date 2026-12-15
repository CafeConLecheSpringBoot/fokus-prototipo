// Código generado con IA a partir de desktop/tests/test_logic.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import org.junit.Test;

import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class MoodTest {

    static final Map<String, Double> NEUTRAL = new LinkedHashMap<String, Double>();

    static {
        Object[][] v = {{"mouthSmileLeft", 0.05}, {"mouthSmileRight", 0.05}, {"mouthFrownLeft", 0.02},
            {"mouthFrownRight", 0.02}, {"browDownLeft", 0.05}, {"browDownRight", 0.05}, {"browInnerUp", 0.08},
            {"browOuterUpLeft", 0.03}, {"browOuterUpRight", 0.03}, {"mouthPressLeft", 0.05},
            {"mouthPressRight", 0.05}, {"noseSneerLeft", 0.0}, {"noseSneerRight", 0.0}, {"eyeWideLeft", 0.03},
            {"eyeWideRight", 0.03}};
        for (Object[] p : v) {
            NEUTRAL.put((String) p[0], (Double) p[1]);
        }
    }

    private static Map<String, Double> face(Object... kv) {
        Map<String, Double> b = new LinkedHashMap<String, Double>(NEUTRAL);
        for (int i = 0; i < kv.length; i += 2) {
            b.put((String) kv[i], (Double) kv[i + 1]);
        }
        return b;
    }

    private static double feed(MoodTracker tr, double t, double seconds, Map<String, Double> blend, double jaw) {
        for (int i = 0; i < (int) Math.round(seconds * 10); i++) {
            tr.feed(blend, jaw, t + i / 10.0);
        }
        return t + seconds;
    }

    private static double feed(MoodTracker tr, double t, double seconds, Map<String, Double> blend) {
        return feed(tr, t, seconds, blend, 0.05);
    }

    private static String top(MoodTracker tr, double t) {
        return MoodLogic.topMood(tr.reading(t).scores);
    }

    @Test
    public void necesitaReferenciaNeutraYLuegoLeeExpresiones() {
        MoodTracker tr = new MoodTracker();
        double t = feed(tr, 0, 3, NEUTRAL);
        assertTrue(tr.reading(t).calibLeft > 0);
        t = feed(tr, t, 8, NEUTRAL);
        assertEquals("calm", top(tr, t));
        t = feed(tr, t, 4, face("mouthSmileLeft", 0.6, "mouthSmileRight", 0.6));
        assertEquals("happy", top(tr, t));
        t = feed(tr, t, 4, face("browDownLeft", 0.45, "browDownRight", 0.45, "mouthPressLeft", 0.35,
                "mouthPressRight", 0.35));
        assertEquals("tense", top(tr, t));
    }

    @Test
    public void laReferenciaEsPersonal() {
        MoodTracker tr = new MoodTracker();
        Map<String, Double> resting = face("mouthFrownLeft", 0.3, "mouthFrownRight", 0.3);
        double t = feed(tr, 0, 12, resting);
        t = feed(tr, t, 4, resting);
        assertEquals("calm", top(tr, t));
    }

    @Test
    public void ignoraLosBostezos() {
        MoodTracker tr = new MoodTracker();
        double t = feed(tr, 0, 12, NEUTRAL);
        t = feed(tr, t, 4, face("eyeWideLeft", 0.6, "eyeWideRight", 0.6, "browInnerUp", 0.5), 0.8);
        assertEquals("calm", top(tr, t));
    }

    private static Map<String, Double> z(Object... kv) {
        Map<String, Double> d = new HashMap<String, Double>();
        for (String f : MoodLogic.FEATURES) {
            d.put(f, 0.0);
        }
        for (int i = 0; i < kv.length; i += 2) {
            d.put((String) kv[i], (Double) kv[i + 1]);
        }
        return d;
    }

    @Test
    public void puntuacionesYValencia() {
        assertEquals("focus", MoodLogic.topMood(MoodLogic.scores(z("bdown", 0.15))));
        assertEquals("low", MoodLogic.topMood(MoodLogic.scores(z("frown", 0.25, "binner", 0.1))));
        assertEquals("surprise", MoodLogic.topMood(MoodLogic.scores(z("wide", 0.3, "binner", 0.2, "bouter", 0.2))));
        int happy = MoodLogic.valence(MoodLogic.scores(z("smile", 0.4)));
        int neutral = MoodLogic.valence(MoodLogic.scores(z()));
        int sad = MoodLogic.valence(MoodLogic.scores(z("frown", 0.3)));
        assertTrue(happy > 80);
        assertEquals(50, neutral);
        assertTrue(neutral > sad);
    }

    @Test
    public void laEtiquetaTardaUnosSegundosEnCambiar() {
        MoodLabeler lab = new MoodLabeler();
        Map<String, Double> calm = new HashMap<String, Double>();
        calm.put("happy", 0.1);
        Map<String, Double> happy = new HashMap<String, Double>();
        happy.put("happy", 0.9);
        assertEquals("calm", lab.update(calm));
        assertEquals(Arrays.asList("calm", "calm", "happy"),
                Arrays.asList(lab.update(happy), lab.update(happy), lab.update(happy)));
        assertEquals("happy", lab.update(calm));
    }
}
