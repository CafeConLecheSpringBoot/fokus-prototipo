"""Captura de la webcam y análisis con MediaPipe en un hilo aparte.

El vídeo no se guarda ni se envía: de cada fotograma solo salen números.
OpenCV y MediaPipe se importan dentro del hilo, después de crear la QApplication,
para que el Qt que trae OpenCV no interfiera con PySide6.
"""
from __future__ import annotations

import threading
import time
from typing import Any

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from .face import analyze, distance_cm, head_pose, posture_score
from .fatigue import EyeSample, FatigueTracker
from .light import estimate as light_estimate
from .model import Reading
from .mood import MoodTracker
from .paths import model_path

FPS = 10


class CameraWorker(QThread):
    frame = Signal(QImage)
    status = Signal(str)
    failed = Signal(str)

    def __init__(self, index: int, calibration: dict[str, Any] | None):
        super().__init__()
        self.index = index
        self.cal = calibration
        base = calibration.get("base") if calibration else None
        # las calibraciones de la v0.1 no tienen la referencia de la cabeza: se toma al ver la cara
        self.base = base if base and "off" in base else None
        self.tracker = FatigueTracker()
        self.mood = MoodTracker()
        self.lock = threading.Lock()
        self.last: dict[str, Any] | None = None
        self.has_model = False
        self._stop = False

    def stop(self) -> None:
        self._stop = True
        self.wait(3000)

    def run(self) -> None:
        try:
            import cv2
            import numpy as np

            from .mp import load
            mp, BaseOptions, vision = load()
        except Exception as e:  # pragma: no cover - depende del entorno
            self.failed.emit(f"No se pudieron cargar OpenCV o MediaPipe: {e}")
            return

        cap = cv2.VideoCapture(self.index)
        if not cap.isOpened():
            self.failed.emit("No se pudo abrir la cámara. Revisa el permiso de cámara del sistema "
                             "o prueba otro número de cámara en Configuración.")
            return

        self.status.emit("Cargando modelo de landmarks…")
        landmarker = None
        try:
            opts = vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(model_path())),
                running_mode=vision.RunningMode.VIDEO, num_faces=1,
                output_face_blendshapes=True, output_facial_transformation_matrixes=True)
            landmarker = vision.FaceLandmarker.create_from_options(opts)
            self.has_model = True
            self.status.emit("Cámara activa · " + ("calibrada" if self.cal else "sin calibrar"))
        except Exception as e:  # pragma: no cover
            self.status.emit(f"Sin modelo de landmarks ({e}): solo se mide la luz")

        t0 = time.monotonic()
        last_ts = -1
        weights = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        try:
            while not self._stop:
                ok, bgr = cap.read()
                if not ok:
                    self.msleep(50)
                    continue
                now = time.monotonic()
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                h, w = rgb.shape[:2]
                small = cv2.resize(rgb, (64, 48)).astype(np.float32)
                lum = (small @ weights) / 2.55
                light, _ = light_estimate(float(lum.mean()))
                r: dict[str, Any] = {"light": light, "backlit": False, "face": False, "dist": None, "post": None, "geo": None, "head": None}

                if landmarker is not None:
                    ts = max(last_ts + 1, int((now - t0) * 1000))
                    last_ts = ts
                    res = landmarker.detect_for_video(
                        mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)), ts)
                    if res.face_landmarks:
                        blend = ({c.category_name: c.score for c in res.face_blendshapes[0]}
                                 if res.face_blendshapes else None)
                        mat = res.facial_transformation_matrixes[0] if res.facial_transformation_matrixes else None
                        g = analyze(res.face_landmarks[0], w, h, blend, mat)
                        pts = res.face_landmarks[0]
                        x0, x1 = (int(min(max(f(p.x for p in pts), 0), 1) * 64) for f in (min, max))
                        y0, y1 = (int(min(max(f(p.y for p in pts), 0), 1) * 48) for f in (min, max))
                        if x1 - x0 >= 2 and y1 - y0 >= 2:
                            r["light"], r["backlit"] = light_estimate(float(lum.mean()),
                                                                      float(lum[y0:y1, x0:x1].mean()))
                        with self.lock:
                            if self.base is None:
                                self.base = g
                            r.update(face=True, geo=g, dist=distance_cm(g["ipd"], w, self.cal),
                                     post=posture_score(g, self.base), head=head_pose(g, self.base))
                            self.tracker.feed(EyeSample(g["lid"], g["ear"], g["jaw"], g["pitch"], g["yaw"]), now)
                            self.mood.feed(blend, g["jaw"], now)
                    else:
                        with self.lock:
                            self.tracker.lost_face()
                with self.lock:
                    self.last = r

                prev = cv2.resize(cv2.flip(rgb, 1), (320, 240))
                self.frame.emit(QImage(prev.data, 320, 240, 320 * 3, QImage.Format.Format_RGB888).copy())
                spent = time.monotonic() - now
                self.msleep(max(1, int((1 / FPS - spent) * 1000)))
        finally:
            cap.release()
            if landmarker is not None:
                landmarker.close()

    def snapshot(self, now: float) -> Reading:
        with self.lock:
            r = self.last
            if r is None:
                return Reading(None, None, None, False, None, {"faceDetected": False, "cameraReady": False})
            present = r["face"] if self.has_model else True
            fat = self.tracker.reading(now) if present and self.has_model else None
            mood = self.mood.reading(now) if r["face"] and self.has_model else None
            return Reading(r["dist"], r["light"], r["post"], present, fat,
                           {"faceDetected": r["face"], "calibrated": bool(self.cal), "landmarks": self.has_model,
                            "backlit": r.get("backlit", False)},
                           r["head"], mood)

    def preview_state(self) -> dict[str, Any]:
        """Para el asistente de calibración: ¿se ve la cara, de frente y con luz?"""
        with self.lock:
            r = self.last or {}
            g = r.get("geo") or {}
            return {"ready": bool(self.last), "face": bool(r.get("face")), "light": r.get("light"),
                    "front": bool(g) and abs(g.get("off", 1)) < 0.25, "has_model": self.has_model}

    def calibrate(self, dist_cm: float) -> dict[str, Any] | None:
        """Toma la posición actual como referencia de distancia, postura y ojos."""
        with self.lock:
            r = self.last
            if not r or not r["face"]:
                return None
            g = r["geo"]
            self.cal = {"distance_cm": dist_cm, "ipd_px": g["ipd"], "base": g,
                        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
            self.base = g
            self.tracker.reset()
            self.mood.reset()
            return self.cal
