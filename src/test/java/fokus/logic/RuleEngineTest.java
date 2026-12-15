// Código generado con IA a partir de desktop/tests/test_logic.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import org.junit.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

public class RuleEngineTest {

    @Test
    public void esperaLaPersistenciaYLuegoRespetaElTiempoEntreAvisos() {
        RuleEngine r = new RuleEngine();
        List<Integer> fired = new ArrayList<Integer>();
        for (int t = 0; t < 200; t++) {
            if (r.check("x", 1, true, false, t, 10, 60)) {
                fired.add(t);
            }
        }
        assertEquals(Arrays.asList(10, 70, 130, 190), fired);
    }

    @Test
    public void laZonaIntermediaNoReiniciaLaCuenta() {
        RuleEngine r = new RuleEngine();
        r.check("x", 1, true, false, 0, 10, 60);
        r.check("x", 1, false, false, 5, 10, 60);
        assertTrue(r.check("x", 1, true, false, 10, 10, 60));
    }

    @Test
    public void reiniciaSiEstaClaramenteBienOFaltaElValor() {
        RuleEngine r = new RuleEngine();
        r.check("x", 1, true, false, 0, 10, 60);
        r.check("x", 1, false, true, 5, 10, 60);
        assertFalse(r.check("x", 1, true, false, 10, 10, 60));
        r.check("y", 1, true, false, 0, 10, 60);
        r.check("y", null, false, false, 5, 10, 60);
        assertFalse(r.check("y", 1, true, false, 10, 10, 60));
    }

    @Test
    public void watchingDaElProgresoHastaElAviso() {
        RuleEngine r = new RuleEngine();
        r.check("x", 1, true, false, 0, 10, 60);
        assertEquals(4.0, r.watching("x", 4), 1e-9);
        r.check("x", 1, true, false, 10, 10, 60);
        assertNull(r.watching("x", 11));
    }

    @Test
    public void pomodoroAlternaTrabajoYDescanso() {
        Pomodoro p = new Pomodoro(1, 1);
        List<String> events = new ArrayList<String>();
        for (int i = 0; i < 120; i++) {
            String e = p.tick();
            if (e != null) {
                events.add(e);
            }
        }
        assertEquals(Arrays.asList("break", "work"), events);
    }

    @Test
    public void silenciarYNoMolestarNuncaCallanElSueno() {
        RuleEngine r = new RuleEngine();
        r.mute("dist", 100);
        for (int t = 0; t < 50; t++) {
            assertFalse(r.check("dist", 1, true, false, t, 0, 0));
        }
        assertTrue(r.check("dist", 1, true, false, 150, 0, 0));
        r.dndUntil = 300;
        assertFalse(r.check("post", 1, true, false, 200, 0, 0));
        assertTrue(r.check("sleep", 1, true, false, 200, 0, 0));
    }

    @Test
    public void luz() {
        Light.Estimate bien = Light.estimate(45, null);
        assertTrue(bien.level >= 90 && !bien.backlit);
        assertTrue(Light.estimate(15, null).level < 35);
        Light.Estimate contra = Light.estimate(60, 25.0);
        assertTrue(contra.backlit && contra.level <= 30);
        Light.Estimate cara = Light.estimate(45, 50.0);
        assertTrue(!cara.backlit && cara.level >= 90);
    }
}
