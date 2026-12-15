// Código generado con IA a partir de desktop/fokus/camera.py (v0.3.1). Revisar antes de entregar.
package fokus.source;

import fokus.logic.Calibration;
import fokus.logic.EyeSample;
import fokus.logic.FaceGeometry;
import fokus.logic.FaceMath;
import fokus.logic.FatigueTracker;
import fokus.logic.Light;
import fokus.logic.MoodTracker;
import fokus.model.FatigueReading;
import fokus.model.HeadAngles;
import fokus.model.MoodReading;
import fokus.model.Reading;
import fokus.util.Fmt;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Convierte los fotogramas de la cámara en lecturas: distancia, luz, postura, cabeza, cansancio y ánimo.
 * Es la parte de la antigua camera.py que no depende de la captura, así que se puede probar sin cámara.
 */
public class CameraAnalyzer {
    private Calibration cal;
    private FaceGeometry base;
    private final FatigueTracker tracker = new FatigueTracker();
    private final MoodTracker mood = new MoodTracker();

    // última lectura de un fotograma
    private boolean ready;
    private boolean face;
    private Double light;
    private boolean backlit;
    private Double dist;
    private Double post;
    private HeadAngles head;
    private FaceGeometry geo;

    public CameraAnalyzer(Calibration calibration) {
        this.cal = calibration;
        this.base = calibration == null ? null : calibration.base;
    }

    /** Procesa un fotograma. {@code now} en segundos monótonos. */
    public synchronized void feed(CameraFrame f, double now) {
        ready = true;
        Light.Estimate le = Light.estimate(f.lum, null);
        light = (double) le.level;
        backlit = false;
        face = false;
        dist = null;
        post = null;
        head = null;
        geo = null;
        if (!f.face || f.landmarks.isEmpty()) {
            tracker.lostFace();
            return;
        }
        FaceGeometry g = FaceGeometry.analyze(f.landmarks, f.w, f.h, f.blend, f.matrix);
        if (f.faceLum != null) {
            le = Light.estimate(f.lum, f.faceLum);
            light = (double) le.level;
            backlit = le.backlit;
        }
        if (base == null) {
            base = g;
        }
        face = true;
        geo = g;
        dist = FaceMath.distanceCm(g.ipd, f.w, cal);
        post = FaceMath.postureScore(g, base);
        head = FaceMath.headPose(g, base);
        tracker.feed(new EyeSample(g.lid, g.ear, g.jaw, g.pitch, g.yaw), now);
        mood.feed(f.blend, g.jaw, now);
    }

    /** Lectura para la sesión. */
    public synchronized Reading snapshot(double now) {
        Map<String, Object> flags = new LinkedHashMap<String, Object>();
        if (!ready) {
            flags.put("faceDetected", false);
            flags.put("cameraReady", false);
            return new Reading(null, null, null, false, null, flags, null, null);
        }
        FatigueReading fat = face ? tracker.reading(now) : null;
        MoodReading m = face ? mood.reading(now) : null;
        flags.put("faceDetected", face);
        flags.put("calibrated", cal != null);
        flags.put("landmarks", true);
        flags.put("backlit", backlit);
        return new Reading(dist, light, post, face, fat, flags, head, m);
    }

    /** Para el asistente de calibración: ¿se ve la cara, de frente y con luz? */
    public synchronized Map<String, Object> previewState() {
        Map<String, Object> s = new LinkedHashMap<String, Object>();
        s.put("ready", ready);
        s.put("face", face);
        s.put("light", light);
        s.put("front", geo != null && Math.abs(geo.off) < 0.25);
        return s;
    }

    /** Toma la posición actual como referencia de distancia, postura y ojos. Null si no se ve la cara. */
    public synchronized Calibration calibrate(double distCm) {
        if (!face || geo == null) {
            return null;
        }
        cal = new Calibration(distCm, geo.ipd, geo.copy(), Fmt.iso(LocalDateTime.now()));
        base = cal.base;
        tracker.reset();
        mood.reset();
        return cal;
    }

    public synchronized boolean isCalibrated() {
        return cal != null;
    }
}
