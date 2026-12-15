"""Proceso de la cámara de Fokus (parte en Python de la versión mixta).

Lo arranca la aplicación Java (fokus.source.CameraSource). Lee la webcam con OpenCV, pasa cada
fotograma por MediaPipe Face Landmarker y escribe en la salida estándar una línea JSON por fotograma
con los landmarks que necesita Java, los blendshapes y el brillo. Todos los cálculos (distancia,
postura, cabeza, cansancio, ánimo, luz) se hacen en Java.

El vídeo no se guarda ni se envía a ningún sitio: solo salen números y, con --preview, una
miniatura de 160x120 para la vista previa de la ventana.

Código generado con IA a partir de desktop/fokus/camera.py (v0.3.1). Revisar antes de entregar.
Librerías externas: OpenCV (Apache 2.0), MediaPipe (Apache 2.0), NumPy (BSD).
"""
import argparse
import base64
import json
import sys
import time
from pathlib import Path

# Landmarks que usa fokus.logic.FaceGeometry (pupilas, nariz, contorno, ojos y boca).
LANDMARKS = (1, 10, 13, 14, 33, 61, 133, 145, 152, 159, 234, 263, 291, 362, 374, 386, 454, 468, 473)
FPS = 10
MODEL = Path(__file__).with_name("face_landmarker.task")


def send(obj):
    sys.stdout.write(json.dumps(obj, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser(description="Cámara de Fokus: landmarks de la cara en JSON por stdout")
    ap.add_argument("--camara", type=int, default=0, help="número de la cámara (0 = la principal)")
    ap.add_argument("--preview", action="store_true", help="incluir una miniatura JPEG en cada fotograma")
    args = ap.parse_args()

    try:
        import cv2
        import mediapipe as mp
        import numpy as np
        from mediapipe.tasks.python import BaseOptions, vision
    except ImportError as e:
        send({"type": "error", "msg": f"Faltan librerías de Python ({e.name}). "
                                      "Ejecuta: pip install -r camara/requirements.txt"})
        return 1

    cap = cv2.VideoCapture(args.camara)
    if not cap.isOpened():
        send({"type": "error", "msg": "No se pudo abrir la cámara. Revisa el permiso de cámara del sistema "
                                      "o prueba otro número de cámara en Ajustes."})
        return 1

    send({"type": "status", "msg": "Cargando el modelo de la cara…"})
    # Se pasa el modelo en memoria: con model_asset_path, MediaPipe no abre rutas con tildes en Windows.
    opts = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=MODEL.read_bytes()), running_mode=vision.RunningMode.VIDEO,
        num_faces=1, output_face_blendshapes=True, output_facial_transformation_matrixes=True)
    weights = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    t0 = time.monotonic()
    last_ts = -1
    with vision.FaceLandmarker.create_from_options(opts) as landmarker:
        while True:
            ok, bgr = cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            start = time.monotonic()
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            h, w = rgb.shape[:2]
            lum = (cv2.resize(rgb, (64, 48)).astype(np.float32) @ weights) / 2.55
            out = {"type": "frame", "w": w, "h": h, "lum": round(float(lum.mean()), 2), "face": False}

            ts = max(last_ts + 1, int((start - t0) * 1000))
            last_ts = ts
            res = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)
            if res.face_landmarks:
                pts = res.face_landmarks[0]
                out["face"] = True
                out["lm"] = {str(i): [round(pts[i].x, 5), round(pts[i].y, 5)] for i in LANDMARKS}
                if res.face_blendshapes:
                    out["blend"] = {c.category_name: round(c.score, 4) for c in res.face_blendshapes[0]}
                if res.facial_transformation_matrixes:
                    m = res.facial_transformation_matrixes[0]
                    out["m"] = [float(m[2][0]), float(m[2][1]), float(m[2][2])]
                # brillo de la zona de la cara, para detectar el contraluz
                xs = [min(max(p.x, 0), 1) for p in pts]
                ys = [min(max(p.y, 0), 1) for p in pts]
                x0, x1 = int(min(xs) * 64), int(max(xs) * 64)
                y0, y1 = int(min(ys) * 48), int(max(ys) * 48)
                if x1 - x0 >= 2 and y1 - y0 >= 2:
                    out["faceLum"] = round(float(lum[y0:y1, x0:x1].mean()), 2)

            if args.preview:
                small = cv2.resize(cv2.flip(bgr, 1), (160, 120))
                ok, jpg = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 70])
                if ok:
                    out["jpg"] = base64.b64encode(jpg.tobytes()).decode("ascii")
            try:
                send(out)
            except (BrokenPipeError, OSError):
                break   # la aplicación Java se ha cerrado
            time.sleep(max(0.001, 1 / FPS - (time.monotonic() - start)))
    cap.release()
    return 0


if __name__ == "__main__":
    sys.exit(main())
