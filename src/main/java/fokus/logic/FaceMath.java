// Código generado con IA a partir de desktop/fokus/face.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

import fokus.model.HeadAngles;
import fokus.model.HeadInfo;

/** Distancia, postura y orientación de la cabeza a partir de la geometría de la cara. */
public final class FaceMath {
    /** Distancia media entre pupilas de un adulto, en cm. */
    public static final double IPD_CM = 6.3;

    private FaceMath() {
    }

    /** Con calibración, regla de tres con la distancia medida; sin ella, óptica típica de webcam. */
    public static double distanceCm(double ipdPx, int frameW, Calibration cal) {
        if (cal != null && cal.ipdPx > 0) {
            return cal.distanceCm * cal.ipdPx / ipdPx;
        }
        return 0.75 * frameW * IPD_CM / ipdPx;
    }

    /** 100 = como en la posición de referencia; resta por ladeo, caída, avance e inclinación. */
    public static double postureScore(FaceGeometry g, FaceGeometry base) {
        double pen = Math.max(0.0, Math.abs(g.roll) - 5) * 3
                + Math.max(0.0, g.ypos - base.ypos - 0.03) * 300
                + Math.max(0.0, g.ipd / base.ipd - 1.1) * 150
                + Math.max(0.0, Math.abs(g.pitchRatio - base.pitchRatio) - 0.03) * 400;
        return FaceGeometry.clamp(100 - pen, 0, 100);
    }

    /**
     * Orientación respecto a la posición de referencia y respecto a la cámara.
     * La magnitud sale de la matriz de pose de MediaPipe; el sentido, de los landmarks.
     */
    public static HeadAngles headPose(FaceGeometry g, FaceGeometry base) {
        double dOff = g.off - base.off;
        double dYaw;
        double dPitch;
        double camYaw;
        double camPitch;
        if (g.hasMatrix && base.hasMatrix) {
            dYaw = Math.abs(g.yaw - base.yaw);
            dPitch = Math.abs(g.pitch - base.pitch);
            camYaw = Math.abs(g.yaw);
            camPitch = Math.abs(g.pitch);
        } else {
            dYaw = Math.abs(Math.toDegrees(Math.asin(FaceGeometry.clamp(dOff / 0.9, -1, 1))));
            dPitch = Math.abs(g.pitchRatio - base.pitchRatio) * 200;
            camYaw = Math.abs(Math.toDegrees(Math.asin(FaceGeometry.clamp(g.off / 0.9, -1, 1))));
            camPitch = 0.0;
        }
        return new HeadAngles(dYaw * sgn(dOff), dPitch * sgn(g.pitchRatio - base.pitchRatio),
                g.roll - base.roll, camYaw, camPitch);
    }

    private static int sgn(double v) {
        return v < 0 ? -1 : 1;
    }

    /** Clasifica la orientación. Devuelve null si falta algún ángulo. */
    public static HeadInfo headInfo(Double yaw, Double pitch, Double roll, double headMax) {
        if (yaw == null || pitch == null || roll == null) {
            return null;
        }
        if (Math.abs(yaw) >= headMax) {
            return new HeadInfo("turn", true, "Girada a la " + side(yaw),
                    String.format("Giras la cabeza %.0f° hacia tu %s.", Math.abs(yaw), side(yaw)));
        }
        if (Math.abs(roll) >= 15) {
            return new HeadInfo("tilt", true, "Ladeada",
                    String.format("Inclinas la cabeza %.0f° hacia tu %s.", Math.abs(roll), side(roll)));
        }
        if (pitch >= 20) {
            return new HeadInfo("down", false, "Mirando abajo",
                    String.format("Bajas la cabeza %.0f°. Normal si miras el teclado.", pitch));
        }
        if (pitch <= -15) {
            return new HeadInfo("up", false, "Mirando arriba",
                    String.format("Subes la cabeza %.0f°. ¿La pantalla está muy alta?", -pitch));
        }
        return new HeadInfo("front", false, "De frente",
                String.format("Giro %.0f° · inclinación %.0f° · ladeo %.0f°.",
                        Math.abs(yaw), Math.abs(pitch), Math.abs(roll)));
    }

    private static String side(double v) {
        return v > 0 ? "izquierda" : "derecha";
    }
}
