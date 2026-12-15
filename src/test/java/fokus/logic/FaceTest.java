// Código generado con IA a partir de desktop/tests/test_logic.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import fokus.model.HeadInfo;
import org.junit.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

public class FaceTest {

    /** Cara sintética de frente: pupilas separadas ipdPx píxeles en una imagen w×h. */
    static Map<Integer, double[]> landmarks(double ipdPx, int w, int h) {
        Map<Integer, double[]> pts = new HashMap<Integer, double[]>();
        for (int i : FaceGeometry.LANDMARKS) {
            pts.put(i, new double[] {0.5, 0.5});
        }
        double cx = 0.5;
        double cy = 0.45;
        pts.put(468, new double[] {cx - ipdPx / 2 / w, cy});
        pts.put(473, new double[] {cx + ipdPx / 2 / w, cy});
        pts.put(1, new double[] {cx, cy + 0.08});
        pts.put(10, new double[] {cx, cy - 0.15});
        pts.put(152, new double[] {cx, cy + 0.25});
        int[][] pairs = {{33, 133}, {263, 362}, {61, 291}};
        for (int[] p : pairs) {
            pts.put(p[0], new double[] {cx - 0.05, cy});
            pts.put(p[1], new double[] {cx + 0.05, cy});
        }
        int[][] lids = {{159, 145}, {386, 374}};
        for (int[] p : lids) {
            pts.put(p[0], new double[] {cx, cy - 0.01});
            pts.put(p[1], new double[] {cx, cy + 0.01});
        }
        pts.put(13, new double[] {cx, cy + 0.15});
        pts.put(14, new double[] {cx, cy + 0.16});
        return pts;
    }

    static Map<Integer, double[]> landmarks() {
        return landmarks(100, 640, 480);
    }

    @Test
    public void laDistanciaEsInversaALaSeparacionDeLasPupilas() {
        Calibration cal = new Calibration(60, 100, null, null);
        assertEquals(60, FaceMath.distanceCm(100, 640, cal), 1e-6);
        assertEquals(40, FaceMath.distanceCm(150, 640, cal), 1e-6);
        assertEquals(0.75 * 640 * 6.3 / 100, FaceMath.distanceCm(100, 640, null), 1e-6);
    }

    @Test
    public void analisisYPostura() {
        Map<String, Double> blend = new HashMap<String, Double>();
        blend.put("eyeBlinkLeft", 0.1);
        blend.put("eyeBlinkRight", 0.3);
        blend.put("jawOpen", 0.2);
        FaceGeometry g = FaceGeometry.analyze(landmarks(), 640, 480, blend, null);
        assertEquals(100, g.ipd, 1e-6);
        assertEquals(0.2, g.lid, 1e-6);
        assertEquals(0.2, g.jaw, 1e-9);
        assertEquals(100, FaceMath.postureScore(g, g), 1e-9);
        FaceGeometry closer = FaceGeometry.analyze(landmarks(130, 640, 480), 640, 480, null, null);
        assertTrue(FaceMath.postureScore(closer, g) < 100);
    }

    private static FaceGeometry turned(FaceGeometry g, double dOff, double dYaw) {
        FaceGeometry t = g.copy();
        t.off += dOff;
        t.yaw += dYaw;
        t.hasMatrix = true;
        return t;
    }

    @Test
    public void elSentidoDelGiroSaleDeLaNarizYElTamanoDeLaMatriz() {
        FaceGeometry base = FaceGeometry.analyze(landmarks(), 640, 480, null, null);
        base.hasMatrix = true;
        base.yaw = 0;
        base.pitch = 0;
        assertEquals(30, FaceMath.headPose(turned(base, 0.3, -30), base).yaw, 1e-6);
        assertEquals(-30, FaceMath.headPose(turned(base, -0.3, 30), base).yaw, 1e-6);
        assertEquals(0, FaceMath.headPose(base, base).yaw, 1e-6);
        FaceGeometry nomat = base.copy();
        nomat.hasMatrix = false;
        FaceGeometry moved = nomat.copy();
        moved.off += 0.45;
        assertEquals(30, FaceMath.headPose(moved, nomat).yaw, 0.5);
    }

    @Test
    public void clasificaLaOrientacionDeLaCabeza() {
        assertNull(FaceMath.headInfo(null, 0.0, 0.0, 25));
        assertEquals("front", FaceMath.headInfo(2.0, 3.0, 1.0, 25).key);
        HeadInfo left = FaceMath.headInfo(32.0, 0.0, 0.0, 25);
        assertEquals("turn", left.key);
        assertTrue(left.bad);
        assertEquals("Girada a la izquierda", left.label);
        assertEquals("Girada a la derecha", FaceMath.headInfo(-32.0, 0.0, 0.0, 25).label);
        HeadInfo tilt = FaceMath.headInfo(0.0, 0.0, 18.0, 25);
        assertEquals("tilt", tilt.key);
        assertTrue(tilt.bad);
        HeadInfo down = FaceMath.headInfo(0.0, 25.0, 0.0, 25);
        assertEquals("down", down.key);
        assertFalse(down.bad);
        assertEquals("turn", FaceMath.headInfo(20.0, 0.0, 0.0, 15).key);
    }
}
