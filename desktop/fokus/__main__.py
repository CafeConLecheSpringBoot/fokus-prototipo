"""Punto de entrada: `python -m fokus` o el ejecutable empaquetado.

`--selftest` comprueba sin ventana que Qt, OpenCV, MediaPipe y el modelo cargan y que una sesión
simulada funciona; lo usa la integración continua para validar cada ejecutable.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    selftest = "--selftest" in argv
    if selftest:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PySide6.QtWidgets import QApplication

    app = QApplication(argv)
    app.setApplicationName("Fokus")
    app.setOrganizationName("Fokus")

    from .paths import data_dir
    from .storage import Store
    from .ui.main_window import MainWindow

    if selftest:
        return _selftest(MainWindow, Store)

    store = Store(data_dir() / "fokus.db")
    store.seed_samples_if_empty(datetime.now())
    w = MainWindow(store)
    w.show()
    return app.exec()


def _selftest(MainWindow, Store) -> int:
    import numpy as np

    from .mp import load
    from .paths import model_path

    mp, BaseOptions, vision = load()

    opts = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path())), running_mode=vision.RunningMode.VIDEO,
        num_faces=1, output_face_blendshapes=True, output_facial_transformation_matrixes=True)
    with vision.FaceLandmarker.create_from_options(opts) as lm:
        lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.zeros((480, 640, 3), np.uint8)), 1)

    store = Store()
    store.seed_samples_if_empty(datetime.now())
    w = MainWindow(store)
    w._begin()
    for _ in range(6):
        w._tick()
    assert w.session is not None and w.session.sec == 6
    w._end()
    assert len(store.sessions_since(datetime(2000, 1, 1))) == 7
    print("selftest OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
