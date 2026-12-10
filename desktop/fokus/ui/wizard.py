"""Asistente de configuración: bienvenida → cómo medir → calibración en directo → resumen."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QSpinBox, QStackedWidget,
                               QVBoxLayout, QWidget)

from ..model import SOURCE_HELP, SOURCE_TITLES
from .widgets import LINE, SOFT, TEAL, TEALBG, OptionCard, button, label

if TYPE_CHECKING:
    from .main_window import MainWindow

STEPS = 4


class SetupWizard(QDialog):
    def __init__(self, main: "MainWindow", start_step: int = 0):
        super().__init__(main)
        self.main = main
        self.setWindowTitle("Configurar Fokus")
        self.setModal(True)
        self.setMinimumWidth(620)
        self.count = 0
        self.choice = "cam" if main.s.source == "cam" else None

        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(12)
        self.bars = QHBoxLayout()
        self.bars.setSpacing(6)
        self.bar_w: list[QFrame] = []
        for _ in range(STEPS):
            b = QFrame()
            b.setFixedHeight(5)
            self.bar_w.append(b)
            self.bars.addWidget(b)
        v.addLayout(self.bars)
        self.stack = QStackedWidget()
        v.addWidget(self.stack)
        for build in (self._welcome, self._choose, self._calib, self._done):
            self.stack.addWidget(build())

        self.poll = QTimer(self)
        self.poll.setInterval(400)
        self.poll.timeout.connect(self._poll)
        self._go(start_step)

    # ---------- pasos ----------
    def _page(self, title: str, lead: str) -> tuple[QWidget, QVBoxLayout]:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        t = label(title, "h1", wrap=True)
        t.setStyleSheet("font-size: 24px;")
        v.addWidget(t)
        v.addWidget(label(lead, "muted", wrap=True))
        return w, v

    def _actions(self, v: QVBoxLayout, *buttons) -> None:
        h = QHBoxLayout()
        h.addStretch(1)
        for b in buttons:
            h.addWidget(b)
        v.addStretch(1)
        v.addSpacing(8)
        v.addLayout(h)

    def _welcome(self) -> QWidget:
        w, v = self._page("Trabaja mejor frente a la pantalla",
                          "Fokus vigila cinco hábitos mientras trabajas y solo te avisa cuando hace falta.")
        g = QGridLayout()
        g.setSpacing(8)
        items = [("Distancia", "Que no te acerques demasiado."), ("Luz", "Que no fuerces la vista."),
                 ("Postura", "Que no te encorves."), ("Cabeza", "Que no la tengas girada o ladeada."),
                 ("Cansancio", "Que pares si te cuesta seguir."), ("Pausas", "Que descanses a tiempo.")]
        for i, (t, d) in enumerate(items):
            f = QLabel(f"<b>{t}</b><br><span style='color:#566b7c'>{d}</span>")
            f.setWordWrap(True)
            f.setStyleSheet(f"background: {SOFT}; border-radius: 10px; padding: 10px 12px;")
            g.addWidget(f, i // 2, i % 2)
        v.addLayout(g)
        note = label("Privacidad: la cámara se analiza en tu equipo. No se graba ni se envía ninguna imagen.", wrap=True)
        note.setStyleSheet(f"background: {TEALBG}; border-radius: 10px; padding: 10px 12px;")
        v.addWidget(note)
        self._actions(v, button("Ahora no", "ghost", self.reject), button("Empezar", "primary", lambda: self._go(1)))
        return w

    def _choose(self) -> QWidget:
        w, v = self._page("¿Cómo quieres usar Fokus?", "Puedes cambiarlo después en Ajustes.")
        self.opts: dict[str, OptionCard] = {}
        for key in ("cam", "sim"):
            o = OptionCard(SOURCE_TITLES[key], SOURCE_HELP[key])
            o.clicked.connect(lambda _=False, k=key: self._pick(k))
            self.opts[key] = o
            v.addWidget(o)
        self.choose_btn = button("Continuar", "primary", self._chosen)
        self._actions(v, button("Atrás", "ghost", lambda: self._go(0)), self.choose_btn)
        self._pick(self.choice)
        return w

    def _calib(self) -> QWidget:
        w, v = self._page("Vamos a conocerte", "Siéntate como te sientas para trabajar bien: espalda apoyada, "
                                               "la pantalla a la altura de los ojos y mirándola de frente.")
        row = QHBoxLayout()
        self.preview = QLabel("Abriendo la cámara…")
        self.preview.setFixedSize(320, 240)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("background: black; color: #9fb3c4; border-radius: 10px;")
        row.addWidget(self.preview)
        col = QVBoxLayout()
        self.checks = [label("", wrap=True) for _ in range(4)]
        for c in self.checks:
            col.addWidget(c)
        col.addStretch(1)
        self.count_lbl = label("", "h1")
        self.count_lbl.setStyleSheet(f"font-size: 56px; color: {TEAL};")
        self.count_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(self.count_lbl)
        row.addLayout(col, 1)
        v.addLayout(row)
        d = QHBoxLayout()
        d.addWidget(label("<b>¿A qué distancia estás de la pantalla?</b>"))
        self.dist = QSpinBox()
        self.dist.setRange(30, 120)
        self.dist.setSuffix(" cm")
        cal = self.main.cal
        self.dist.setValue(int(cal["distance_cm"]) if cal else 60)
        d.addWidget(self.dist)
        d.addStretch(1)
        v.addLayout(d)
        v.addWidget(label("Mídela con un metro. Si no tienes, deja 60: es lo habitual.", "muted"))
        self.err = label("", wrap=True)
        self.err.setStyleSheet("background: #fdeaea; border-radius: 10px; padding: 10px 12px;")
        self.err.setVisible(False)
        v.addWidget(self.err)
        self.demo_btn = button("Usar el modo demostración", None, self._use_demo)
        self.demo_btn.setVisible(False)
        self.cal_btn = button("Calibrar", "primary", self._start_count)
        self._actions(v, button("Atrás", "ghost", lambda: self._go(1)), self.demo_btn, self.cal_btn)
        return w

    def _done(self) -> QWidget:
        w, v = self._page("Todo listo", "Mientras trabajas, te avisaremos cuando:")
        self.summary = label("", wrap=True)
        v.addWidget(self.summary)
        v.addWidget(label("Todo lo que midas se guarda en «Mi semana». Puedes cambiar cuánto esperamos antes de "
                          "avisar en Ajustes → Avisos.", "muted", wrap=True))
        self._actions(v, button("Cerrar", "ghost", self.accept),
                      button("Empezar mi primera sesión", "primary", self._start_session))
        return w

    # ---------- lógica ----------
    def _go(self, i: int) -> None:
        self.stack.setCurrentIndex(i)
        for j, b in enumerate(self.bar_w):
            b.setStyleSheet(f"background: {TEAL if j <= i else LINE}; border-radius: 2px;")
        if i == 2:
            self.err.setVisible(False)
            self.demo_btn.setVisible(False)
            self.main.ensure_camera()
            self.poll.start()
        else:
            self.poll.stop()
        if i == 3:
            s = self.main.s
            items = [f"Estés a menos de {s.min_dist:g} cm de la pantalla", "Haya poca luz",
                     "Te encorves durante un rato", "Tengas la cabeza girada o ladeada un rato",
                     "Se te vea cansado o se te cierren los ojos", f"Toque descansar (cada {s.pomo_min} minutos)"]
            self.summary.setText("<br>".join(f"<span style='color:{TEAL}'>✓</span>&nbsp; {t}" for t in items))

    def _pick(self, key: str | None) -> None:
        self.choice = key
        for k, o in self.opts.items():
            o.setChecked(k == key)
        self.choose_btn.setEnabled(key is not None)

    def _chosen(self) -> None:
        self.main.set_source(self.choice, quiet=True)
        self._go(2 if self.choice == "cam" else 3)

    def _use_demo(self) -> None:
        self.main.release_camera()
        self.main.set_source("sim", quiet=True)
        self._go(3)

    def camera_failed(self, msg: str) -> None:
        self.poll.stop()
        self.err.setText(msg)
        self.err.setVisible(True)
        self.demo_btn.setVisible(True)
        self.cal_btn.setEnabled(False)

    def frame(self, img: QImage) -> None:
        if self.stack.currentIndex() == 2:
            self.preview.setPixmap(QPixmap.fromImage(img))

    def _poll(self) -> None:
        cam = self.main.cam
        st = cam.preview_state() if cam else {"ready": False, "face": False, "light": None, "front": False}
        light_ok = st["light"] is not None and st["light"] >= self.main.s.min_light
        rows = [(st["ready"], "Cámara encendida", "Encendiendo la cámara…"),
                (st["face"], "Te vemos la cara", "Colócate frente a la cámara"),
                (st["front"], "Miras de frente", "Gira la cara hacia la pantalla"),
                (light_ok, "Hay luz suficiente", "Necesitamos un poco más de luz")]
        for lb, (ok, yes, no) in zip(self.checks, rows):
            lb.setText(f"<span style='color:{TEAL if ok else '#9aa9b8'}; font-weight:800'>{'✓' if ok else '○'}</span>"
                       f"&nbsp; {yes if ok else no}")
        self.cal_btn.setEnabled(st["face"] and not self.count)

    def _start_count(self) -> None:
        self.count = 3
        self.cal_btn.setEnabled(False)
        self._count_step()

    def _count_step(self) -> None:
        if self.count > 0:
            self.count_lbl.setText(str(self.count))
            self.count -= 1
            QTimer.singleShot(1000, self._count_step)
            return
        self.count_lbl.setText("")
        if self.main.calibrate(float(self.dist.value())):
            self._go(3)
        else:
            self.cal_btn.setEnabled(True)

    def _start_session(self) -> None:
        self.accept()
        self.main.start_from_wizard()

    def done(self, r: int) -> None:  # noqa: D401 - cierra en cualquier caso
        self.poll.stop()
        self.main.wizard_closed()
        super().done(r)
