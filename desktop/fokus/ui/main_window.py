"""Ventana principal: panel en vivo, configuración y estadísticas."""
from __future__ import annotations

import json
import time
from datetime import datetime, timedelta

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QFrame, QGridLayout, QHBoxLayout,
                               QHeaderView, QLabel, QMainWindow, QMenu, QPlainTextEdit, QPushButton,
                               QRadioButton, QScrollArea, QSlider, QSpinBox, QStackedWidget,
                               QSystemTrayIcon, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..camera import CameraWorker
from ..fatigue import fatigue_level
from ..model import ALERTS, SOURCE_MODES, SOURCE_TITLES, Settings
from ..session import Session
from ..sources import SimSource
from ..storage import Store
from .widgets import (MUTE, ORANGE, RED, STYLE, TEAL, BarsChart, DistanceChart, KpiCard, Toasts, card,
                      label, repolish)

FIELDS = [
    ("min_dist", "Distancia mínima", "cm a la pantalla", 30, 120),
    ("min_light", "Luz mínima", "índice estimado 0–100", 0, 100),
    ("pos_min", "Postura mínima", "puntuación 0–100", 0, 100),
    ("pomo_min", "Pomodoro", "minutos de trabajo", 1, 90),
    ("break_min", "Descanso", "minutos", 1, 30),
    ("persist_s", "Persistencia", "segundos antes de avisar", 1, 60),
    ("cooldown_s", "Enfriamiento", "segundos entre avisos del mismo tipo", 5, 600),
    ("sleep_s", "Ojos cerrados", "segundos seguidos para la alerta de sueño", 1, 10),
    ("fat_max", "Cansancio máximo", "puntuación 0–100 que dispara el aviso tras 20 s", 20, 100),
    ("away_s", "Ausencia", "segundos sin cara para marcarte fuera", 5, 300),
]
PRESETS = [("Correcto", (64, 58, 86)), ("Muy cerca", (42, 58, 80)), ("Poca luz", (62, 18, 84)),
           ("Encorvado", (60, 55, 40))]
WEEKDAYS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


def mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60:02d}:{s % 60:02d}"


def dur(sec: float) -> str:
    m = int(round(sec / 60))
    return f"{m // 60} h {m % 60:02d} m" if m >= 60 else f"{m} min"


def clock(sec: float) -> str:
    sec = int(sec)
    return mmss(sec) if sec < 3600 else f"{sec // 3600}:{mmss(sec % 3600)}"


def app_icon() -> QIcon:
    pm = QPixmap(128, 128)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#0f2c45"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(0, 0, 128, 128, 28, 28)
    p.setBrush(QColor("#2cc2b6"))
    p.drawEllipse(84, 84, 18, 18)
    f = QFont()
    f.setPixelSize(84)
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor("white"))
    p.drawText(pm.rect().adjusted(0, -6, -14, 0), Qt.AlignmentFlag.AlignCenter, "f")
    p.end()
    return QIcon(pm)


def scroll(page: QWidget) -> QScrollArea:
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setFrameShape(QFrame.Shape.NoFrame)
    sa.setWidget(page)
    return sa


class MainWindow(QMainWindow):
    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        self.s: Settings = store.load_settings()
        self.cal = store.load_calibration()
        self.sim = SimSource(esp=self.s.source == "esp")
        self.session: Session | None = None
        self.cam: CameraWorker | None = None

        self.setWindowTitle("Fokus")
        self.setWindowIcon(app_icon())
        self.resize(1260, 880)
        self.setStyleSheet(STYLE)

        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self._sidebar())
        self.stack = QStackedWidget()
        self.stack.addWidget(scroll(self._panel()))
        self.stack.addWidget(scroll(self._config()))
        self.stack.addWidget(scroll(self._stats()))
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.toasts = Toasts(root)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(app_icon(), self)
            menu = QMenu()
            show = QAction("Mostrar Fokus", self)
            show.triggered.connect(self.showNormal)
            menu.addAction(show)
            self.tray.setContextMenu(menu)
            self.tray.setToolTip("Fokus")
            self.tray.show()

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)
        self.timer.start()

        self._sync_config()
        self._apply_source_ui()
        self._render_alerts()
        self._refresh_stats()
        self._set_state(False)

    # ---------- estructura ----------
    def _sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(210)
        v = QVBoxLayout(side)
        v.setContentsMargins(14, 22, 14, 16)
        v.setSpacing(4)
        logo = QLabel("fokus<span style='color:#2cc2b6'>.</span>")
        logo.setObjectName("logo")
        v.addWidget(logo)
        v.addWidget(QLabel("DeskFocus · escritorio"))
        v.addSpacing(16)
        self.nav = QButtonGroup(self)
        for i, name in enumerate(["Panel principal", "Configuración", "Estadísticas"]):
            b = QPushButton(name)
            b.setCheckable(True)
            b.setChecked(i == 0)
            self.nav.addButton(b, i)
            v.addWidget(b)
        self.nav.idClicked.connect(self._go)
        v.addStretch(1)
        priv = QLabel("El vídeo se procesa en este equipo. No se guarda ni se envía: solo se generan medidas numéricas.")
        priv.setWordWrap(True)
        v.addWidget(priv)
        return side

    def _go(self, i: int) -> None:
        self.stack.setCurrentIndex(i)
        if i == 2:
            self._refresh_stats()

    def _head(self, v: QVBoxLayout, title: str) -> QHBoxLayout:
        h = QHBoxLayout()
        h.addWidget(label(title, "h1"))
        h.addStretch(1)
        v.addLayout(h)
        return h

    def _page(self) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        page.setObjectName("page")
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 24, 28, 28)
        v.setSpacing(14)
        return page, v

    def _panel(self) -> QWidget:
        page, v = self._page()
        h = self._head(v, "Panel principal")
        self.chip = label("Sin sesión", "chip")
        self.pause_btn = QPushButton("Pausar")
        self.pause_btn.clicked.connect(self._pause)
        self.toggle_btn = QPushButton("Iniciar sesión de trabajo")
        self.toggle_btn.clicked.connect(self._toggle)
        for w in (self.chip, self.pause_btn, self.toggle_btn):
            h.addWidget(w)

        grid = QGridLayout()
        grid.setSpacing(12)
        self.k = {
            "dist": KpiCard("Distancia", TEAL), "light": KpiCard("Luz estimada", ORANGE),
            "post": KpiCard("Postura", TEAL), "pomo": KpiCard("Pomodoro", ORANGE),
            "pres": KpiCard("En el escritorio", TEAL), "fat": KpiCard("Cansancio", ORANGE, meter=True),
        }
        for i, c in enumerate(self.k.values()):
            grid.addWidget(c, i // 3, i % 3)
        for col in range(3):
            grid.setColumnStretch(col, 1)
        v.addLayout(grid)

        body = QHBoxLayout()
        body.setSpacing(14)
        left, right = QVBoxLayout(), QVBoxLayout()
        left.setSpacing(14)
        right.setSpacing(14)

        c, lay = card()
        lay.addWidget(label("Evolución de la distancia · últimos 3 minutos", "h2"))
        self.chart = DistanceChart()
        lay.addWidget(self.chart)
        left.addWidget(c)

        c, lay = card()
        lay.addWidget(label("Lo que recibe el backend", "h2"))
        self.payload = QPlainTextEdit("Inicia una sesión para ver la lectura enviada.")
        self.payload.setReadOnly(True)
        self.payload.setMinimumHeight(300)
        lay.addWidget(self.payload)
        lay.addWidget(label("Es el mismo JSON con webcam, simulación o ESP32: cambiar de fuente no toca las reglas "
                            "ni la persistencia (RNF-04). Aquí las reglas y la base de datos (SQLite) corren en local.",
                            "muted", wrap=True))
        left.addWidget(c)
        left.addStretch(1)

        c, lay = card()
        self.src_title = label("", "h2")
        lay.addWidget(self.src_title)
        self.cam_box = QWidget()
        cb = QVBoxLayout(self.cam_box)
        cb.setContentsMargins(0, 0, 0, 0)
        self.preview = QLabel("Cámara apagada")
        self.preview.setFixedSize(320, 240)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("background: black; color: #9fb3c4; border-radius: 10px;")
        cb.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignHCenter)
        self.cam_status = label("", "muted", wrap=True)
        self.cam_info = label("Ojos y boca se analizan en cada fotograma, sin guardar imágenes.", "muted", wrap=True)
        cb.addWidget(self.cam_status)
        cb.addWidget(self.cam_info)
        lay.addWidget(self.cam_box)

        self.sim_box = QWidget()
        sb = QVBoxLayout(self.sim_box)
        sb.setContentsMargins(0, 0, 0, 0)
        self.sliders: dict[str, tuple[QSlider, QLabel]] = {}
        for key, name, lo, hi, unit in (("d", "Distancia", 30, 100, " cm"), ("l", "Luz", 0, 100, ""),
                                        ("p", "Postura", 0, 100, "")):
            row = QHBoxLayout()
            row.addWidget(label(name), 0)
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(lo, hi)
            sl.setValue(int(getattr(self.sim, key)))
            out = label(f"{sl.value()}{unit}")
            out.setMinimumWidth(52)
            out.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            sl.valueChanged.connect(lambda val, k=key, o=out, u=unit: (setattr(self.sim, k, float(val)),
                                                                      o.setText(f"{val}{u}")))
            row.addWidget(sl, 1)
            row.addWidget(out)
            sb.addLayout(row)
            self.sliders[key] = (sl, out)
        pg = QGridLayout()
        pg.setSpacing(6)
        buttons = [(n, lambda _=False, vals=vals, n=n: self._preset(n, vals)) for n, vals in PRESETS]
        self.toggles: dict[str, QPushButton] = {}
        for i, (n, fn) in enumerate(buttons):
            b = QPushButton(n)
            b.clicked.connect(fn)
            pg.addWidget(b, i // 3, i % 3)
        extra = [("away", "Ausente", True), ("drowsy", "Somnoliento", True), ("sleep", "Ojos cerrados", True),
                 ("yawn", "Bostezo", False), ("nod", "Cabezada", False)]
        for j, (key, n, toggle) in enumerate(extra, start=len(buttons)):
            b = QPushButton(n)
            b.setCheckable(toggle)
            b.clicked.connect(lambda checked=False, k=key: self._sim_event(k, checked))
            if toggle:
                self.toggles[key] = b
            pg.addWidget(b, j // 3, j % 3)
        sb.addLayout(pg)
        sb.addWidget(label("Mueve los controles o pulsa un escenario. Un aviso salta cuando el problema dura 10 s; "
                           "ojos cerrados avisa a los 2 s; somnoliento, bostezos y cabezadas suben la puntuación "
                           "de cansancio. Correcto lo devuelve todo a la normalidad.", "muted", wrap=True))
        lay.addWidget(self.sim_box)
        right.addWidget(c)

        c, lay = card()
        lay.addWidget(label("Alertas recientes", "h2"))
        self.alerts_lbl = label("", wrap=True)
        self.alerts_lbl.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.alerts_lbl)
        right.addWidget(c)
        right.addStretch(1)

        body.addLayout(left, 17)
        body.addLayout(right, 10)
        v.addLayout(body)
        return page

    def _config(self) -> QWidget:
        page, v = self._page()
        h = self._head(v, "Configuración")
        reset = QPushButton("Restablecer valores")
        reset.setObjectName("danger")
        reset.clicked.connect(self._reset)
        h.addWidget(reset)

        cols = QHBoxLayout()
        cols.setSpacing(14)
        left = QVBoxLayout()
        left.setSpacing(14)

        c, lay = card()
        lay.addWidget(label("Fuente de datos preferida", "h2"))
        self.src_group = QButtonGroup(self)
        for key, title, desc in (
                ("cam", "Webcam del equipo", "Modo previsto. Landmarks faciales con MediaPipe, en local. "
                                             "Necesita permiso de cámara."),
                ("sim", "Simulación", "Para demostrar y probar las reglas sin cámara."),
                ("esp", "ESP32 + sensores", "Alternativa. Aquí se simula: HC-SR04, LDR y flexor.")):
            rb = QRadioButton(title)
            rb.setProperty("key", key)
            self.src_group.addButton(rb)
            lay.addWidget(rb)
            lay.addWidget(label(desc, "muted", wrap=True))
        self.src_group.buttonToggled.connect(self._source_changed)
        row = QHBoxLayout()
        row.addWidget(label("Número de cámara"))
        row.addStretch(1)
        self.cam_index = QSpinBox()
        self.cam_index.setRange(0, 9)
        self.cam_index.valueChanged.connect(lambda val: self._set("camera_index", val))
        row.addWidget(self.cam_index)
        lay.addLayout(row)
        left.addWidget(c)

        c, lay = card()
        lay.addWidget(label("Calibración", "h2"))
        lay.addWidget(label("1. Pon la fuente en Webcam e inicia una sesión.\n"
                            "2. Siéntate recto a una distancia medida con flexómetro.\n"
                            "3. Escribe esa distancia y pulsa Calibrar.", wrap=True))
        row = QHBoxLayout()
        row.addWidget(label("Distancia medida (cm)"))
        row.addStretch(1)
        self.cal_dist = QSpinBox()
        self.cal_dist.setRange(30, 120)
        self.cal_dist.setValue(60)
        row.addWidget(self.cal_dist)
        lay.addLayout(row)
        row = QHBoxLayout()
        b = QPushButton("Calibrar ahora")
        b.setObjectName("primary")
        b.clicked.connect(self._calibrate)
        row.addWidget(b)
        self.cal_chip = label("", "chip")
        row.addWidget(self.cal_chip)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(label("Sin calibrar, la distancia se calcula con una óptica típica de webcam y puede fallar "
                            "en varios centímetros (riesgo R1). Los ojos se recalibran solos en los primeros 30 s "
                            "de cada sesión.", "muted", wrap=True))
        left.addWidget(c)
        left.addStretch(1)

        c, lay = card()
        lay.addWidget(label("Umbrales configurables", "h2"))
        g = QGridLayout()
        g.setVerticalSpacing(10)
        self.inputs: dict[str, QSpinBox | QCheckBox] = {}
        for i, (key, title, helptext, lo, hi) in enumerate(FIELDS):
            box = QVBoxLayout()
            box.setSpacing(0)
            box.addWidget(label(f"<b>{title}</b>"))
            box.addWidget(label(helptext, "muted"))
            g.addLayout(box, i, 0)
            sp = QSpinBox()
            sp.setRange(lo, hi)
            sp.valueChanged.connect(lambda val, k=key: self._set(k, val))
            g.addWidget(sp, i, 1)
            self.inputs[key] = sp
        for j, (key, title) in enumerate((("alerts", "Avisos en pantalla y en el sistema"),
                                          ("sound", "Sonido de alertas")), start=len(FIELDS)):
            cb = QCheckBox(title)
            cb.toggled.connect(lambda val, k=key: self._set(k, val))
            g.addWidget(cb, j, 0, 1, 2)
            self.inputs[key] = cb
        lay.addLayout(g)

        cols.addLayout(left, 1)
        cols.addWidget(c, 1, Qt.AlignmentFlag.AlignTop)
        v.addLayout(cols)
        v.addStretch(1)
        return page

    def _stats(self) -> QWidget:
        page, v = self._page()
        h = self._head(v, "Estadísticas")
        chip = label("Últimos 7 días", "chip")
        chip.setProperty("state", "off")
        h.addWidget(chip)
        self.clear_btn = QPushButton("Borrar ejemplos")
        self.clear_btn.clicked.connect(self._clear_samples)
        h.addWidget(self.clear_btn)

        row = QHBoxLayout()
        row.setSpacing(12)
        self.st = {"time": KpiCard("Tiempo registrado", TEAL), "alerts": KpiCard("Número de alertas", ORANGE),
                   "pos": KpiCard("Postura favorable", TEAL)}
        for c in self.st.values():
            row.addWidget(c, 1)
        v.addLayout(row)

        mid = QHBoxLayout()
        mid.setSpacing(14)
        c, lay = card()
        lay.addWidget(label("Alertas por día", "h2"))
        self.bars = BarsChart()
        lay.addWidget(self.bars)
        legend = "   ".join(f"<span style='color:{col}'>■</span> {name}" for name, _, _, col in ALERTS.values())
        lg = label(legend, "muted", wrap=True)
        lg.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(lg)
        mid.addWidget(c, 17)
        c, lay = card()
        lay.addWidget(label("Recomendaciones", "h2"))
        self.recs = label("", wrap=True)
        self.recs.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.recs)
        lay.addStretch(1)
        mid.addWidget(c, 10)
        v.addLayout(mid)

        c, lay = card()
        lay.addWidget(label("Sesiones", "h2"))
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Inicio", "Fuente", "Duración", "Alertas", "Postura"])
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setMinimumHeight(260)
        lay.addWidget(self.table)
        self.sample_note = label("Las sesiones marcadas como ejemplo son datos de demostración, no mediciones reales.",
                                 "muted")
        lay.addWidget(self.sample_note)
        v.addWidget(c)
        v.addStretch(1)
        return page

    # ---------- ajustes ----------
    def _sync_config(self) -> None:
        for key, w in self.inputs.items():
            w.blockSignals(True)
            if isinstance(w, QCheckBox):
                w.setChecked(bool(getattr(self.s, key)))
            else:
                w.setValue(int(getattr(self.s, key)))
            w.blockSignals(False)
        self.src_group.blockSignals(True)
        for b in self.src_group.buttons():
            b.setChecked(b.property("key") == self.s.source)
        self.src_group.blockSignals(False)
        self.cam_index.blockSignals(True)
        self.cam_index.setValue(self.s.camera_index)
        self.cam_index.blockSignals(False)
        if self.cal:
            self.cal_chip.setText(f"Calibrada a {self.cal['distance_cm']:g} cm")
            self.cal_chip.setProperty("state", "")
        else:
            self.cal_chip.setText("Sin calibrar")
            self.cal_chip.setProperty("state", "off")
        repolish(self.cal_chip)

    def _set(self, key: str, value) -> None:
        setattr(self.s, key, value)
        self.store.save_settings(self.s)
        if key == "min_dist" and self.session:
            self.chart.update_data(self.session.series, self.s.min_dist)

    def _source_changed(self, button, checked: bool) -> None:
        if not checked:
            return
        if self.session:
            self._end()
        self.s.source = button.property("key")
        self.sim.esp = self.s.source == "esp"
        self.store.save_settings(self.s)
        self._apply_source_ui()
        self.toasts.show_toast("Fuente cambiada", f"{SOURCE_TITLES[self.s.source]}. "
                               "El contrato JSON y las reglas no cambian.", TEAL, 4000)

    def _apply_source_ui(self) -> None:
        self.src_title.setText(SOURCE_TITLES[self.s.source])
        self.cam_box.setVisible(self.s.source == "cam")
        self.sim_box.setVisible(self.s.source != "cam")

    def _reset(self) -> None:
        source = self.s.source
        self.s.__dict__.update(Settings(source=source).__dict__)
        self.store.save_settings(self.s)
        self.cal = None
        self.store.save_calibration(None)
        self._sync_config()
        self.toasts.show_toast("Valores restablecidos", "Umbrales por defecto y calibración borrada.", TEAL, 4000)

    def _calibrate(self) -> None:
        if self.s.source != "cam" or not self.cam:
            self.toasts.show_toast("No se puede calibrar", "Elige Webcam, inicia una sesión y colócate "
                                   "frente a la cámara.", RED)
            return
        cal = self.cam.calibrate(float(self.cal_dist.value()))
        if cal is None:
            self.toasts.show_toast("No se puede calibrar", "No se ve tu cara en la cámara.", RED)
            return
        self.cal = cal
        self.store.save_calibration(cal)
        self._sync_config()
        self.toasts.show_toast("Calibración guardada", f"Referencia de distancia y postura a {cal['distance_cm']:g} cm. "
                               "Los ojos se recalibran en los próximos 30 s.", TEAL)

    # ---------- simulación ----------
    def _preset(self, name: str, vals: tuple[int, int, int]) -> None:
        if name == "Correcto":
            self.sim.normal()
            for b in self.toggles.values():
                b.setChecked(False)
        for key, val in zip("dlp", vals):
            self.sliders[key][0].setValue(val)

    def _sim_event(self, key: str, checked: bool) -> None:
        now = time.monotonic()
        if key == "away":
            self.sim.away = checked
        elif key == "drowsy":
            self.sim.drowsy = checked
        elif key == "sleep":
            self.sim.sleep_since = now if checked else None
        elif key == "yawn":
            self.sim.yawns.append(now)
        elif key == "nod":
            self.sim.nods.append(now)

    # ---------- sesión ----------
    def _toggle(self) -> None:
        if self.session:
            self._end()
        else:
            self._begin()

    def _begin(self) -> None:
        if self.s.source == "cam":
            self.cam = CameraWorker(self.s.camera_index, self.cal)
            self.cam.frame.connect(lambda img: self.preview.setPixmap(QPixmap.fromImage(img)))
            self.cam.status.connect(self.cam_status.setText)
            self.cam.failed.connect(self._cam_failed)
            self.cam_status.setText("Abriendo la cámara…")
            self.cam.start()
        self.session = Session(self.store, self.s, SOURCE_MODES[self.s.source], datetime.now())
        self._set_state(False)
        self._render_alerts()

    def _cam_failed(self, msg: str) -> None:
        self.toasts.show_toast("No se pudo usar la cámara", msg, RED, 9000)
        self._end()

    def _end(self) -> None:
        if self.cam:
            self.cam.stop()
            self.cam = None
            self.preview.clear()
            self.preview.setText("Cámara apagada")
            self.cam_status.setText("")
        if self.session:
            summary = self.session.end(datetime.now())
            if summary["saved"]:
                self.toasts.show_toast("Sesión guardada", f"{dur(summary['duration_s'])} · {summary['alerts']} alertas",
                                       TEAL, 4000)
            self.session = None
        self._set_state(False)
        self._render_alerts()
        self._refresh_stats()

    def _pause(self) -> None:
        if self.session:
            self.session.paused = not self.session.paused
            self._set_state(False)

    def _set_state(self, away: bool) -> None:
        on = self.session is not None
        self.toggle_btn.setText("Finalizar sesión" if on else "Iniciar sesión de trabajo")
        self.toggle_btn.setObjectName("" if on else "primary")
        repolish(self.toggle_btn)
        self.pause_btn.setVisible(on)
        self.pause_btn.setText("Reanudar" if on and self.session.paused else "Pausar")
        if not on:
            text, state = "Sin sesión", "off"
        elif self.session.paused:
            text, state = "En pausa", "warn"
        elif away:
            text, state = "Fuera del escritorio", "warn"
        else:
            text, state = "Sesión en curso", ""
        self.chip.setText(text)
        self.chip.setProperty("state", state)
        repolish(self.chip)

    def _tick(self) -> None:
        if not self.session or self.session.paused:
            return
        now, wall = time.monotonic(), datetime.now()
        r = self.cam.snapshot(now) if self.cam else self.sim.read(now)
        res = self.session.tick(r, now, wall)
        self.payload.setPlainText("POST /api/v1/readings\n" + json.dumps(res.payload, indent=2, ensure_ascii=False))
        for k in res.raised:
            self._notify(k)
        if res.returned_after:
            self.toasts.show_toast("De vuelta al escritorio", f"Has estado fuera {dur(res.returned_after)}.", TEAL)
        if res.break_over:
            self.toasts.show_toast("Fin del descanso", "Empieza otro bloque de trabajo.", TEAL)
        self._render_live(res, now, r.fatigue)
        self.chart.update_data(self.session.series, self.s.min_dist)
        self._set_state(res.away)
        if self.cam and self.cam.has_model:
            p, f = res.payload, r.fatigue
            if not r.present:
                txt = "Sin cara en imagen: cuenta como ausencia."
            elif f and f.calib_left:
                txt = f"Aprendiendo cómo son tus ojos abiertos: mira a la pantalla con normalidad {f.calib_left} s."
            elif p["perclos"] is not None:
                txt = (("Ojos cerrados %.1f s" % p["eyesClosedSec"]) if p["eyesClosedSec"] else "Ojos abiertos")
                txt += (f" · {p['blinkRate']} parp./min de {p['blinkMs']} ms · PERCLOS {p['perclos']} %"
                        f" · {p['yawns5m']} bostezos · {p['nods5m']} cabezadas")
                if f and f.valid < 0.6:
                    txt += " · mirando fuera de la pantalla, se descartan esos fotogramas"
            else:
                txt = ""
            self.cam_info.setText(txt)

    def _watch(self, key: str, now: float) -> str:
        w = self.session.rules.watching(key, now)
        if w is None:
            return ""
        return f" · {min(self.s.persist_s, round(w))}/{self.s.persist_s} s"

    def _render_live(self, res, now: float, f) -> None:
        s, p, ses = self.s, res.payload, self.session
        d, lt, ps = p["distanceCm"], p["lightEstimate"], p["postureScore"]
        self.k["dist"].set("–" if d is None else f"{round(d)} cm",
                           ("Sin cara detectada" if d is None else f"Umbral {s.min_dist:g} cm") + self._watch("dist", now),
                           d is not None and d < s.min_dist)
        self.k["light"].set("–" if lt is None else str(lt), f"Índice 0–100 · mín. {s.min_light:g}" + self._watch("light", now),
                            lt is not None and lt < s.min_light)
        self.k["post"].set("–" if ps is None else ("Correcta" if ps >= s.pos_min else "Revisar"),
                           ("Sin datos" if ps is None else f"Puntuación {ps}") + self._watch("post", now),
                           ps is not None and ps < s.pos_min)
        self.k["pomo"].set(mmss(ses.pomo.left), ("Trabajo" if ses.pomo.phase == "work" else "Descanso")
                           + f" · sesión {dur(ses.sec)}")
        if res.away:
            sub = f"Fuera del escritorio desde hace {dur(now - ses.away_since)}"
        else:
            sub = f"Presente · {round(ses.present_s / max(1, ses.sec) * 100)} % de la sesión"
            if ses.away_s:
                sub += f" · fuera {dur(ses.away_s)}"
        self.k["pres"].set(clock(ses.present_s), sub, res.away)

        value, sub, bad, score = "–", "Sin datos de ojos", False, 0.0
        if f is not None and f.calib_left:
            value, sub = "Calibrando", f"Mira a la pantalla con normalidad · {f.calib_left} s"
        elif p["fatigueScore"] is not None:
            score = p["fatigueScore"]
            sleeping = p["eyesClosedSec"] >= s.sleep_s
            value = "¡Despierta!" if sleeping else fatigue_level(score)
            bad = sleeping or score >= s.fat_max
            sub = f"Puntuación {score} de 100 · " + (", ".join(res.why) if res.why else "sin señales")
        elif s.source == "esp":
            sub = "Los sensores del ESP32 no ven los ojos"
        self.k["fat"].set(value, sub, bad)
        self.k["fat"].set_meter(score, RED if score >= s.fat_max else ORANGE if score >= 30 else TEAL)

    def _notify(self, k: str) -> None:
        _, msg, rec, color = ALERTS[k]
        self._render_alerts()
        if not self.s.alerts:
            return
        self.toasts.show_toast(msg, rec, color, 8000 if k == "sleep" else 6000)
        if self.tray and not self.isActiveWindow():
            self.tray.showMessage(msg, rec, QSystemTrayIcon.MessageIcon.Warning, 8000)
        if self.s.sound:
            for i in range(3 if k == "sleep" else 1):
                QTimer.singleShot(i * 400, QApplication.beep)

    def _render_alerts(self) -> None:
        items = self.session.alerts[:6] if self.session else []
        if not items:
            self.alerts_lbl.setText(f"<span style='color:{MUTE}'>Sin alertas en esta sesión.</span>")
            return
        rows = []
        for k, at in items:
            _, msg, rec, color = ALERTS[k]
            rows.append(f"<tr><td style='padding:8px 10px;border-left:4px solid {color};background:#f4f7fa'>"
                        f"<b>{msg}</b> <span style='color:{MUTE}'>{at:%H:%M}</span><br>{rec}</td></tr>")
        self.alerts_lbl.setText("<table width='100%' cellspacing='0' style='margin:0'>"
                                + "<tr><td style='height:6px'></td></tr>".join(rows) + "</table>")

    # ---------- estadísticas ----------
    def _refresh_stats(self) -> None:
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        start = today - timedelta(days=6)
        rows = self.store.sessions_since(start)
        tot = sum(r["duration_s"] for r in rows)
        n_alerts = sum(sum(r["counts"].values()) for r in rows)
        with_pres = [r for r in rows if r["present_s"] is not None]
        pres_tot = sum(r["duration_s"] for r in with_pres)
        sub = f"{len(rows)} {'sesión' if len(rows) == 1 else 'sesiones'}"
        if pres_tot:
            sub += f" · en el escritorio {round(sum(r['present_s'] for r in with_pres) / pres_tot * 100)} %"
        self.st["time"].set(dur(tot) if tot else "0 min", sub)
        per_h = f"{n_alerts / (tot / 3600):.1f} por hora".replace(".", ",") if tot else "–"
        self.st["alerts"].set(str(n_alerts), per_h)
        fav_rows = [r for r in rows if r["fav"] is not None and r["duration_s"]]
        fav_tot = sum(r["duration_s"] for r in fav_rows)
        fav = round(sum(r["fav"] * r["duration_s"] for r in fav_rows) / fav_tot) if fav_tot else None
        self.st["pos"].set("–" if fav is None else f"{fav} %", "Lecturas sobre el umbral")

        days = []
        for i in range(7):
            d0 = start + timedelta(days=i)
            counts = {k: 0 for k in ALERTS}
            for r in rows:
                if d0 <= r["start"] < d0 + timedelta(days=1):
                    for k, n in r["counts"].items():
                        counts[k] = counts.get(k, 0) + n
            days.append((WEEKDAYS[d0.weekday()], counts))
        self.bars.update_data(days, {k: v[3] for k, v in ALERTS.items()})

        by = sorted(((k, sum(r["counts"].get(k, 0) for r in rows)) for k in ALERTS), key=lambda x: -x[1])
        by = [x for x in by if x[1]][:3]
        if not rows:
            self.recs.setText("Aún no hay sesiones. Inicia una desde el panel.")
        elif not by:
            self.recs.setText("Sin alertas esta semana. Mantén los hábitos.")
        else:
            self.recs.setText("<br><br>".join(f"<b>{ALERTS[k][0]} · {n} alertas</b><br>{ALERTS[k][2]}" for k, n in by))

        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            start_txt = f"{WEEKDAYS[r['start'].weekday()]} {r['start']:%d/%m %H:%M}" + ("  · ejemplo" if r["sample"] else "")
            vals = [start_txt, r["source"], dur(r["duration_s"]), str(sum(r["counts"].values())),
                    "–" if r["fav"] is None else f"{round(r['fav'])} %"]
            for j, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if j >= 2:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if j == 0 and r["sample"]:
                    it.setForeground(QColor(ORANGE))
                self.table.setItem(i, j, it)
        has = self.store.has_samples()
        self.clear_btn.setVisible(has)
        self.sample_note.setVisible(has)

    def _clear_samples(self) -> None:
        self.store.delete_samples()
        self._refresh_stats()

    # ---------- ventana ----------
    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self.toasts.place()

    def closeEvent(self, e) -> None:
        self._end()
        super().closeEvent(e)
