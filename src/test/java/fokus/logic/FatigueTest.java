// Código generado con IA a partir de desktop/tests/test_logic.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import fokus.model.FatigueReading;
import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class FatigueTest {

    private static double feed(FatigueTracker tr, double t, double seconds, double lid, double jaw, double pitch) {
        int fps = 10;
        for (int i = 0; i < (int) Math.round(seconds * fps); i++) {
            tr.feed(new EyeSample(lid, 0.3, jaw, pitch, 0.0), t + i / (double) fps);
        }
        return t + seconds;
    }

    private static double feed(FatigueTracker tr, double t, double seconds) {
        return feed(tr, t, seconds, 0.1, 0, 0);
    }

    @Test
    public void primeroNecesitaUnaReferencia() {
        FatigueTracker tr = new FatigueTracker(5);
        feed(tr, 0, 2);
        assertEquals(3, tr.reading(2).calibLeft);
    }

    @Test
    public void cuentaParpadeosYParpadeosLentos() {
        FatigueTracker tr = new FatigueTracker(2);
        double t = feed(tr, 0, 3);
        for (int i = 0; i < 6; i++) {
            t = feed(tr, t, 0.2, 0.95, 0, 0);
            t = feed(tr, t, 2);
        }
        t = feed(tr, t, 0.5, 0.95, 0, 0);
        t = feed(tr, t, 1);
        FatigueReading f = tr.reading(t);
        assertTrue(f.blinkRate > 0);
        assertTrue(f.longBlinks > 0);
        assertEquals(1, f.micro);
    }

    @Test
    public void mirarAbajoNoCuentaComoOjosCerrados() {
        FatigueTracker tr = new FatigueTracker(2);
        double t = feed(tr, 0, 3);
        t = feed(tr, t, 10, 0.9, 0, 25);
        FatigueReading f = tr.reading(t);
        assertEquals(0, f.closedFor, 1e-9);
        assertEquals(0, f.perclos, 1e-9);
        assertTrue(f.valid < 0.5);
    }

    @Test
    public void ojosCerradosSeguidos() {
        FatigueTracker tr = new FatigueTracker(2);
        double t = feed(tr, 0, 3);
        t = feed(tr, t, 3, 0.95, 0, 0);
        assertTrue(tr.reading(t).closedFor >= 2.5);
    }

    @Test
    public void bostezoYCabezada() {
        FatigueTracker tr = new FatigueTracker(2);
        double t = feed(tr, 0, 3);
        t = feed(tr, t, 2, 0.1, 0.8, 0);
        t = feed(tr, t, 0.5, 0.95, 0, 0);
        t = feed(tr, t, 1, 0.95, 0, 20);
        t = feed(tr, t, 1);
        FatigueReading f = tr.reading(t);
        assertEquals(1, f.yawns);
        assertEquals(1, f.nods);
    }

    @Test
    public void nivelesDeCansancio() {
        FatigueReading calm = new FatigueReading();
        calm.perclos = 3;
        calm.blinkRate = 15;
        calm.blinkMs = 150;
        FatigueScore a = FatigueScore.of(calm, 10);
        assertTrue(a.score < 5);
        assertTrue(a.why.isEmpty());

        FatigueReading tired = new FatigueReading();
        tired.perclos = 25;
        tired.longBlinks = 6;
        tired.blinkMs = 420;
        tired.yawns = 3;
        tired.micro = 2;
        tired.nods = 1;
        FatigueScore b = FatigueScore.of(tired, 120);
        assertEquals(100, b.score, 1e-6);
        assertEquals(2, b.why.size());
        assertEquals("Atento", FatigueScore.level(10));
        assertEquals("Muy cansado", FatigueScore.level(80));
    }
}
