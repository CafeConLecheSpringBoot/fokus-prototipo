"""Ventana principal: «Ahora» (estado en vivo), «Mi semana» (resumen guardado) y «Ajustes»."""
from __future__ import annotations

import json
import time
from datetime import datetime, timedelta

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QDoubleSpinBox, QFileDialog, QFrame,
                               QGridLayout, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMenu, QMessageBox,
                               QPlainTextEdit, QPushButton, QScrollArea, QSlider, QSpinBox, QStackedWidget,
                               QSystemTrayIcon, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..camera import CameraWorker
from ..fatigue import fatigue_level
from ..mood import MOOD_COLORS, MOOD_ORDER, MOODS
from ..model import (ALERTS, POMOS, SENS, SENS_NOTES, SOURCE_HELP, SOURCE_MODES, SOURCE_SHORT, SOURCE_TITLES,
                     Settings)
from ..session import Session
from ..sources import SimSource
from ..storage import Store
from .widgets import (AMBER, MUTE, NAVY, RED, STYLE, TEAL, VIOLET, AlertList, BarsChart, CheckTile,
                      DistanceChart, Fold, Hero, LineChart, MoodMix, OptionCard, Ring, Segmented, Toasts, button, card,
                      label, set_state)

FIELDS = [
    ("min_dist", "Distancia mínima", "En centímetros. Por debajo te avisamos.", 30, 120, 1),
    ("min_light", "Luz mínima", "Nivel de 0 a 100 en la imagen de la cámara.", 0, 100, 1),
    ("pos_min", "Postura mínima", "Puntuación de 0 a 100 respecto a tu calibración.", 0, 100, 1),
    ("head_max", "Giro de cabeza máximo", "Grados hacia un lado antes de avisar.", 10, 60, 1),
    ("persist_s", "Espera antes de avisar", "Segundos que debe durar un problema.", 1, 60, 1),
    ("cooldown_s", "Tiempo entre avisos", "Segundos mínimos entre dos avisos del mismo tipo.", 5, 600, 1),
    ("sleep_s", "Ojos cerrados", "Segundos seguidos para el aviso de sueño.", 1, 10, 0.5),
    ("fat_max", "Nivel de cansancio para avisar", "De 0 a 100. Más bajo, avisa antes.", 20, 100, 1),
    ("away_s", "Ausencia", "Segundos sin verte para contar que te has ido.", 5, 300, 1),
    ("pomo_min", "Concentración", "Minutos de cada bloque.", 1, 120, 1),
    ("break_min", "Descanso", "Minutos de cada pausa.", 1, 30, 1),
]
SENS_KEYS = ("persist_s", "cooldown_s", "fat_max", "sleep_s")
WEEKDAYS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
WEEKDAYS_LONG = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
TIPS = {
    "dist": "Aleja la pantalla o el portátil: con el brazo estirado deberías tocarla con la punta de los dedos.",
    "light": "Trabaja con una luz encendida detrás o al lado de la pantalla, no a tu espalda.",
    "post": "Sube la pantalla a la altura de los ojos y apoya los pies en el suelo.",
    "head": "Coloca la pantalla justo delante de ti. Si usas dos monitores, el principal debe quedar centrado.",
    "sleep": "Si te cuesta mantener los ojos abiertos, para: un descanso corto rinde más que forzarte.",
    "fatigue": "Haz pausas cortas cada hora y bebe agua.",
    "mood": "Cuando notes el ceño fruncido, suelta los hombros y respira hondo. Una pausa corta también ayuda.",
}
HELP = {
    "dist": "Medimos la separación entre tus pupilas: cuanto más grandes se ven, más cerca estás. "
            "Calibrar con un metro la hace más exacta.",
    "light": "Cuánta luz te llega a la cara, de 0 a 100, según la imagen de la cámara. No son lux: la cámara se ajusta sola, así que solo baja cuando de verdad falta luz o la tienes detrás.",
    "post": "Comparamos la posición de tu cabeza con la que tenías al calibrar: si baja, se adelanta o se "
            "inclina, la postura empeora.",
    "head": "Calculamos hacia dónde apunta tu cara: giro a izquierda o derecha, mirar arriba o abajo y ladeo. "
            "Avisamos si la mantienes girada un rato, porque fuerza el cuello.",
    "fatigue": "Aprendemos cómo son tus ojos abiertos y vigilamos párpados pesados, parpadeos lentos, "
               "bostezos y cabezadas.",
    "mood": "Leemos gestos de tu cara (sonrisa, ceño, labios apretados, comisuras, cejas) comparados con tu cara "
            "en reposo. Es una estimación, no un diagnóstico, y solo se guardan números.",
}
SCENARIOS = [("ok", "Todo bien", False), ("near", "Muy cerca", False), ("dark", "Poca luz", False),
             ("slouch", "Encorvado", False), ("side", "Miro a un lado", False), ("tilt", "Cabeza ladeada", False),
             ("away", "Me levanto", True), ("drowsy", "Con sueño", True), ("sleep", "Cierro los ojos", True),
             ("yawn", "Bostezo", False), ("nod", "Cabezada", False),
             ("m_happy", "Sonrío", True), ("m_focus", "Me concentro", True), ("m_tense", "Me agobio", True),
             ("m_low", "Desanimado", True), ("m_surprise", "Sorprendido", True)]


def mmss(s: float) -> str:
    s = max(0, int(round(s)))
    return f"{s // 60:02d}:{s % 60:02d}"


def dur(sec: float) -> str:
    m = int(round(sec / 60))
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def app_icon() -> QIcon:
    pm = QPixmap(128, 128)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#0f2c45"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(0, 0, 128, 128, 28, 28)
    p.setBrush(QColor("#35c6ba"))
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
        store.close_open_sessions()
        self.s: Settings = store.load_settings()
        self.cal = store.load_calibration()
        self.sim = SimSource(esp=self.s.source == "esp")
        self.session: Session | None = None
        self.cam: CameraWorker | None = None
        self.wizard = None
        self.dnd_until = 0.0
        self.last = None

        self.setWindowTitle("Fokus")
        self.setWindowIcon(app_icon())
        self.resize(1280, 900)
        self.setStyleSheet(STYLE)

        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self._sidebar())
        self.stack = QStackedWidget()
        self.stack.addWidget(scroll(self._now_page()))
        self.stack.addWidget(scroll(self._week_page()))
        self.stack.addWidget(scroll(self._settings_page()))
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

        self._sync_settings()
        self._render_now()
        self._render_alerts()
        self._refresh_stats()

    # ======================================================== estructura
    def _sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(210)
        v = QVBoxLayout(side)
        v.setContentsMargins(14, 22, 14, 16)
        v.setSpacing(4)
        logo = QLabel("fokus<span style='color:#35c6ba'>.</span>")
        logo.setObjectName("logo")
        v.addWidget(logo)
        v.addSpacing(18)
        self.nav = QButtonGroup(self)
        for i, name in enumerate(["Ahora", "Mi semana", "Ajustes"]):
            b = QPushButton(name)
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self.nav.addButton(b, i)
            v.addWidget(b)
        self.nav.idClicked.connect(self._go)
        v.addStretch(1)
        priv = QLabel("La cámara se analiza en tu equipo. No se graba ni se envía nada.")
        priv.setWordWrap(True)
        v.addWidget(priv)
        return side

    def _go(self, i: int) -> None:
        self.nav.button(i).setChecked(True)
        self.stack.setCurrentIndex(i)
        if i == 1:
            self._refresh_stats()

    def _page(self, title: str) -> tuple[QWidget, QVBoxLayout, QHBoxLayout]:
        page = QWidget()
        page.setObjectName("page")
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 24, 28, 28)
        v.setSpacing(14)
        h = QHBoxLayout()
        h.addWidget(label(title, "h1"))
        h.addStretch(1)
        v.addLayout(h)
        return page, v, h

    # ------------------------------------------------------------ Ahora
    def _now_page(self) -> QWidget:
        page, v, h = self._page("Ahora")
        self.pause_btn = button("Pausar", None, self._pause)
        self.toggle_btn = button("Empezar sesión", "primary", self._toggle)
        h.addWidget(self.pause_btn)
        h.addWidget(self.toggle_btn)

        self.banner = QFrame()
        self.banner.setObjectName("banner")
        bl = QHBoxLayout(self.banner)
        bl.setContentsMargins(16, 10, 12, 10)
        bl.addWidget(label("<b>¿Primera vez?</b> Configura Fokus en un minuto: elige cómo medir y deja que "
                           "aprenda cómo te sientas.", wrap=True), 1)
        bl.addWidget(button("Configurar", "primary", lambda: self.open_wizard(0)))
        bl.addWidget(button("Ahora no", "ghost", self._dismiss_banner))
        v.insertWidget(0, self.banner)

        self.hero = Hero()
        v.addWidget(self.hero)

        grid = QGridLayout()
        grid.setSpacing(12)
        self.tiles = {k: CheckTile("Ánimo" if k == "mood" else ALERTS[k][0], HELP[k], compass=k == "head",
                                   face=k == "mood")
                      for k in ("dist", "light", "post", "head", "fatigue", "mood")}
        for i, t in enumerate(self.tiles.values()):
            grid.addWidget(t, i // 3, i % 3)
            grid.setColumnStretch(i % 3, 1)
        v.addLayout(grid)

        row = QHBoxLayout()
        row.setSpacing(14)
        c, lay = card()
        lay.addWidget(label("Pausas", "h2"))
        pr = QHBoxLayout()
        self.ring = Ring()
        pr.addWidget(self.ring)
        pc = QVBoxLayout()
        pc.addStretch(1)
        self.pomo_next = label("", "muted", wrap=True)
        pc.addWidget(self.pomo_next)
        self.skip_btn = button("Descansar ahora", None, self._skip)
        pc.addWidget(self.skip_btn, 0, Qt.AlignmentFlag.AlignLeft)
        pc.addStretch(1)
        pr.addLayout(pc, 1)
        lay.addLayout(pr)
        row.addWidget(c, 10)
        c, lay = card()
        ah = QHBoxLayout()
        ah.addWidget(label("Avisos", "h2"))
        ah.addStretch(1)
        self.dnd_btn = button("No molestar 30 min", None, self._dnd)
        ah.addWidget(self.dnd_btn)
        lay.addLayout(ah)
        self.alert_list = AlertList()
        self.alert_list.ack.connect(self._ack)
        self.alert_list.mute.connect(self._mute)
        lay.addWidget(self.alert_list)
        lay.addStretch(1)
        row.addWidget(c, 14)
        v.addLayout(row)

        # modo demostración
        self.demo, lay = card("demo")
        dh = QHBoxLayout()
        dh.addWidget(label("Modo demostración", "h2"))
        dh.addStretch(1)
        dh.addWidget(button("Usar mi cámara", "ghost", lambda: self._go(2)))
        lay.addLayout(dh)
        self.demo_note = label("", "muted", wrap=True)
        lay.addWidget(self.demo_note)
        chips = QGridLayout()
        chips.setSpacing(8)
        self.chip_btns: dict[str, QPushButton] = {}
        for i, (key, name, toggle) in enumerate(SCENARIOS):
            b = button(name, "chip")
            b.setCheckable(toggle)
            b.clicked.connect(lambda checked=False, k=key: self._scenario(k, checked))
            self.chip_btns[key] = b
            chips.addWidget(b, i // 6, i % 6)
        lay.addLayout(chips)
        fine = Fold("Ajuste fino")
        fine.setStyleSheet("QFrame#card { border: none; }")
        self.sliders: dict[str, tuple[QSlider, QLabel, str]] = {}
        for key, name, lo, hi, unit in (("d", "Distancia", 30, 100, " cm"), ("l", "Luz", 0, 100, ""),
                                        ("p", "Postura", 0, 100, ""), ("yaw", "Giro cabeza", -50, 50, "°"),
                                        ("roll", "Ladeo cabeza", -30, 30, "°")):
            r = QHBoxLayout()
            n = label(name)
            n.setMinimumWidth(110)
            r.addWidget(n)
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(lo, hi)
            out = label("")
            out.setMinimumWidth(56)
            out.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            sl.valueChanged.connect(lambda val, k=key, o=out, u=unit: (setattr(self.sim, k, float(val)),
                                                                      o.setText(f"{val}{u}")))
            r.addWidget(sl, 1)
            r.addWidget(out)
            fine.lay.addLayout(r)
            self.sliders[key] = (sl, out, unit)
        lay.addWidget(fine)
        self._sync_sliders()
        v.addWidget(self.demo)

        # cámara
        self.camcard, lay = card()
        chh = QHBoxLayout()
        chh.addWidget(label("Tu cámara", "h2"))
        chh.addStretch(1)
        chh.addWidget(button("Volver a calibrar", None, lambda: self.open_wizard(2)))
        lay.addLayout(chh)
        cr = QHBoxLayout()
        cr.setSpacing(16)
        self.preview = QLabel("Cámara apagada")
        self.preview.setFixedSize(320, 240)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("background: black; color: #9fb3c4; border-radius: 10px;")
        cr.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignTop)
        cc = QVBoxLayout()
        self.cam_status = label("Cámara apagada.", "muted", wrap=True)
        cc.addWidget(self.cam_status)
        ag = QGridLayout()
        ag.setSpacing(8)
        self.angles: dict[str, QLabel] = {}
        for i, (key, name) in enumerate((("yaw", "Giro"), ("pitch", "Arriba / abajo"), ("roll", "Ladeo"),
                                         ("cam", "Ángulo de tu cara respecto a la cámara"))):
            box = QLabel()
            box.setStyleSheet("background: #eef3f7; border-radius: 10px; padding: 8px 10px;")
            box.setTextFormat(Qt.TextFormat.RichText)
            self.angles[key] = box
            box.setProperty("name", name)
            ag.addWidget(box, i // 3, i % 3, 1, 3 if key == "cam" else 1)
        cc.addLayout(ag)
        self.cam_info = label("", "muted", wrap=True)
        cc.addWidget(self.cam_info)
        cc.addWidget(label("Solo se usan números (distancia, apertura de ojos, giro de la cabeza). "
                           "La imagen no sale de tu equipo.", "muted", wrap=True))
        cc.addStretch(1)
        cr.addLayout(cc, 1)
        lay.addLayout(cr)
        v.addWidget(self.camcard)

        tech = Fold("Detalles técnicos")
        th = QHBoxLayout()
        th.setSpacing(16)
        l1 = QVBoxLayout()
        l1.addWidget(label("<b>Distancia en los últimos 3 minutos</b>"))
        self.chart = DistanceChart()
        l1.addWidget(self.chart)
        th.addLayout(l1, 14)
        l2 = QVBoxLayout()
        l2.addWidget(label("<b>Lectura enviada al backend</b>"))
        self.payload = QPlainTextEdit("Empieza una sesión para ver la lectura.")
        self.payload.setReadOnly(True)
        self.payload.setMinimumHeight(320)
        l2.addWidget(self.payload)
        l2.addWidget(label("El mismo JSON llega con cámara, demostración o sensores ESP32 (RNF-04). Las reglas y "
                           "la base de datos (SQLite) corren en local.", "muted", wrap=True))
        th.addLayout(l2, 10)
        tech.lay.addLayout(th)
        v.addWidget(tech)
        v.addStretch(1)
        return page

    # ------------------------------------------------------------ Mi semana
    def _week_page(self) -> QWidget:
        page, v, h = self._page("Mi semana")
        h.addWidget(button("Descargar mis datos (CSV)", None, self._export))
        self.clear_btn = button("Quitar datos de ejemplo", None, self._clear_samples)
        h.addWidget(self.clear_btn)

        c, lay = card()
        lay.setContentsMargins(22, 20, 22, 20)
        self.in_t = label("", "big", wrap=True)
        self.in_d = label("", "muted", wrap=True)
        self.in_d.setStyleSheet("font-size: 14px;")
        lay.addWidget(self.in_t)
        lay.addWidget(self.in_d)
        v.addWidget(c)

        g = QGridLayout()
        g.setSpacing(12)
        self.kpis: dict[str, tuple[QLabel, QLabel]] = {}
        for i, (key, title) in enumerate((("time", "Tiempo trabajando"), ("rate", "Avisos por hora"),
                                          ("pos", "Con buena postura"), ("dist", "Distancia media"),
                                          ("head", "Con la cabeza de frente"), ("fat", "Cansancio medio"))):
            c, lay = card()
            lay.setSpacing(2)
            lay.addWidget(label(title, "small"))
            val, sub = label("–", "kpi"), label("", "muted", wrap=True)
            lay.addWidget(val)
            lay.addWidget(sub)
            self.kpis[key] = (val, sub)
            g.addWidget(c, i // 3, i % 3)
            g.setColumnStretch(i % 3, 1)
        v.addLayout(g)

        c, lay = card()
        mh = QHBoxLayout()
        mh.addWidget(label("Tu ánimo esta semana", "h2"))
        mh.addStretch(1)
        self.mood_kpi = label("", "muted")
        mh.addWidget(self.mood_kpi)
        lay.addLayout(mh)
        self.mood_mix = MoodMix()
        lay.addWidget(self.mood_mix)
        self.mood_leg = label("", "muted", wrap=True)
        self.mood_leg.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.mood_leg)
        lay.addWidget(label("Estimación a partir de tus gestos, no un diagnóstico. Solo con la cámara.", "small"))
        v.addWidget(c)

        row = QHBoxLayout()
        row.setSpacing(14)
        c, lay = card()
        lay.addWidget(label("Tiempo frente a la pantalla", "h2"))
        self.tbars = BarsChart(fmt=lambda s: "0" if not s else (f"{s / 3600:.1f} h".replace(".", ",")
                                                                 if s >= 3600 else f"{round(s / 60)} m"),
                               min_max=1800)
        lay.addWidget(self.tbars)
        row.addWidget(c, 1)
        c, lay = card()
        lay.addWidget(label("Avisos por día", "h2"))
        self.bars = BarsChart()
        lay.addWidget(self.bars)
        legend = "   ".join(f"<span style='color:{col}'>■</span> {name}" for name, _, _, col in ALERTS.values())
        lg = label(legend, "muted", wrap=True)
        lg.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(lg)
        row.addWidget(c, 1)
        v.addLayout(row)

        row = QHBoxLayout()
        row.setSpacing(14)
        c, lay = card()
        lay.addWidget(label("Tu última sesión, minuto a minuto", "h2"))
        self.last_s = label("", "muted", wrap=True)
        lay.addWidget(self.last_s)
        self.line = LineChart()
        lay.addWidget(self.line)
        lg = label(f"<span style='color:{TEAL}'>━</span> Postura &nbsp;&nbsp; <span style='color:{NAVY}'>━</span> "
                   f"Cabeza de frente &nbsp;&nbsp; <span style='color:{VIOLET}'>━</span> Cansancio &nbsp;&nbsp; "
                   f"<span style='color:#d0607a'>━</span> Ánimo", "muted")
        lg.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(lg)
        row.addWidget(c, 14)
        c, lay = card()
        lay.addWidget(label("Qué puedes mejorar", "h2"))
        self.tips = QVBoxLayout()
        self.tips.setSpacing(8)
        lay.addLayout(self.tips)
        lay.addStretch(1)
        row.addWidget(c, 10)
        v.addLayout(row)

        hist = Fold("Historial de sesiones")
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["Inicio", "Cómo se midió", "Duración", "Avisos", "Buena postura",
                                              "Distancia", "De frente", "Ánimo"])
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setMinimumHeight(280)
        hist.lay.addWidget(self.table)
        self.sample_note = label("Las sesiones marcadas como ejemplo son datos de demostración.", "muted")
        hist.lay.addWidget(self.sample_note)
        v.addWidget(hist)
        v.addStretch(1)
        return page

    # ------------------------------------------------------------ Ajustes
    def _settings_page(self) -> QWidget:
        page, v, _ = self._page("Ajustes")

        c, lay = card()
        lay.addWidget(label("Cómo te medimos", "h2"))
        lay.addWidget(label("Elige de dónde salen los datos. Puedes cambiarlo cuando quieras.", "muted"))
        r = QHBoxLayout()
        self.src_opts: dict[str, OptionCard] = {}
        for key in ("cam", "sim", "esp"):
            o = OptionCard(SOURCE_TITLES[key], SOURCE_HELP[key])
            o.clicked.connect(lambda _=False, k=key: self.set_source(k))
            self.src_opts[key] = o
            r.addWidget(o)
        lay.addLayout(r)
        r = QHBoxLayout()
        self.cal_btn = button("Calibrar ahora", None, lambda: self.open_wizard(2))
        r.addWidget(self.cal_btn)
        self.cal_st = label("", "muted")
        r.addWidget(self.cal_st)
        r.addStretch(1)
        r.addWidget(label("Número de cámara"))
        self.cam_index = QSpinBox()
        self.cam_index.setRange(0, 9)
        self.cam_index.valueChanged.connect(lambda val: self._set("camera_index", val))
        r.addWidget(self.cam_index)
        lay.addLayout(r)
        v.addWidget(c)

        c, lay = card()
        lay.addWidget(label("Avisos", "h2"))
        lay.addWidget(label("Cuánto esperamos antes de avisarte y cada cuánto repetimos un aviso.", "muted"))
        self.sens = Segmented([("suave", "Suave"), ("normal", "Normal"), ("estricta", "Estricta")])
        self.sens.changed.connect(self._set_sens)
        lay.addWidget(self.sens)
        self.sens_note = label("", "muted", wrap=True)
        lay.addWidget(self.sens_note)
        self.chk: dict[str, QCheckBox] = {}
        for key, title in (("alerts", "Mostrar avisos en pantalla y en el sistema"),
                           ("sound", "Sonido: un pitido corto; tres si parece que te duermes")):
            cb = QCheckBox(title)
            cb.toggled.connect(lambda val, k=key: self._set(k, val))
            self.chk[key] = cb
            lay.addWidget(cb)
        v.addWidget(c)

        c, lay = card()
        lay.addWidget(label("Pausas", "h2"))
        lay.addWidget(label("Bloques de concentración con un descanso al final (técnica Pomodoro).", "muted"))
        self.pomos = Segmented([(f"{a},{b}", f"{a} + {b} min") for a, b in POMOS])
        self.pomos.changed.connect(self._set_pomo)
        lay.addWidget(self.pomos)
        v.addWidget(c)

        adv = Fold("Opciones avanzadas")
        g = QGridLayout()
        g.setVerticalSpacing(10)
        self.inputs: dict[str, QSpinBox | QDoubleSpinBox] = {}
        for i, (key, title, helptext, lo, hi, step) in enumerate(FIELDS):
            box = QVBoxLayout()
            box.setSpacing(0)
            box.addWidget(label(f"<b>{title}</b>"))
            box.addWidget(label(helptext, "muted"))
            g.addLayout(box, i, 0)
            sp = QDoubleSpinBox() if step < 1 else QSpinBox()
            sp.setRange(lo, hi)
            if step < 1:
                sp.setSingleStep(step)
                sp.setDecimals(1)
            sp.valueChanged.connect(lambda val, k=key: self._set_field(k, val))
            g.addWidget(sp, i, 1)
            self.inputs[key] = sp
        g.setColumnStretch(0, 1)
        adv.lay.addLayout(g)
        adv.lay.addWidget(button("Volver a los valores recomendados", "danger", self._reset),
                          0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(adv)

        c, lay = card()
        lay.addWidget(label("Tus datos", "h2"))
        lay.addWidget(label("Se guardan solo en este equipo, cada pocos segundos mientras dura la sesión.", "muted"))
        r = QHBoxLayout()
        r.addWidget(button("Ver la configuración guiada", None, lambda: self.open_wizard(0)))
        r.addWidget(button("Borrar todo el historial", "danger", self._wipe))
        r.addStretch(1)
        lay.addLayout(r)
        v.addWidget(c)
        v.addStretch(1)
        return page

    # ======================================================== ajustes
    def _sync_settings(self) -> None:
        s = self.s
        for key, w in self.inputs.items():
            w.blockSignals(True)
            w.setValue(getattr(s, key))
            w.blockSignals(False)
        for key, cb in self.chk.items():
            cb.blockSignals(True)
            cb.setChecked(bool(getattr(s, key)))
            cb.blockSignals(False)
        for k, o in self.src_opts.items():
            o.setChecked(k == s.source)
        self.cam_index.blockSignals(True)
        self.cam_index.setValue(s.camera_index)
        self.cam_index.blockSignals(False)
        self.sens.select(s.sens if s.sens in SENS else None)
        self.sens_note.setText(SENS_NOTES.get(s.sens, SENS_NOTES["custom"]))
        self.pomos.select(f"{s.pomo_min},{s.break_min}")
        self.cal_btn.setEnabled(s.source == "cam")
        if s.source != "cam":
            self.cal_st.setText("La calibración solo hace falta con la cámara.")
        elif self.cal:
            self.cal_st.setText(f"Calibrado a {self.cal['distance_cm']:g} cm.")
        else:
            self.cal_st.setText("Aún sin calibrar.")
        self.banner.setVisible(not s.welcomed)
        self.demo.setVisible(s.source != "cam")
        self.camcard.setVisible(s.source == "cam")
        self.demo_note.setText(
            "Estás usando los sensores ESP32 simulados. Prueba distancia, luz y postura." if s.source == "esp"
            else "Simula situaciones y mira cómo responde Fokus. Los avisos saltan cuando el problema dura "
                 "unos segundos.")

    def _save(self) -> None:
        self.store.save_settings(self.s)

    def _set(self, key: str, value) -> None:
        setattr(self.s, key, value)
        self._save()

    def _set_field(self, key: str, value) -> None:
        setattr(self.s, key, value)
        if key in SENS_KEYS:
            self.s.sens = "custom"
        self._save()
        self._sync_settings()

    def _set_sens(self, key: str) -> None:
        for k, v in SENS[key].items():
            setattr(self.s, k, v)
        self.s.sens = key
        self._save()
        self._sync_settings()

    def _set_pomo(self, key: str) -> None:
        a, b = (int(x) for x in key.split(","))
        self.s.pomo_min, self.s.break_min = a, b
        if self.session:
            self.session.pomo.work_s, self.session.pomo.break_s = a * 60, b * 60
            if self.session.pomo.phase == "work":
                self.session.pomo.left = min(self.session.pomo.left, a * 60)
        self._save()
        self._sync_settings()
        self._render_pomo()

    def _reset(self) -> None:
        keep = {k: getattr(self.s, k) for k in ("source", "camera_index", "welcomed")}
        self.s.__dict__.update(Settings(**keep).__dict__)
        self._save()
        self._sync_settings()
        self.toasts.show_toast("Valores recomendados", "Hemos vuelto a los valores por defecto.", TEAL, 4000)

    def set_source(self, key: str, quiet: bool = False) -> None:
        if key == self.s.source:
            self._sync_settings()
            return
        if self.session:
            self._end()
        self.s.source = key
        self.sim.esp = key == "esp"
        self._save()
        self._sync_settings()
        if not quiet:
            self.toasts.show_toast("Listo", f"{SOURCE_TITLES[key]}. Empieza una sesión cuando quieras.", TEAL, 4000)

    def _dismiss_banner(self) -> None:
        self.s.welcomed = True
        self._save()
        self.banner.setVisible(False)

    # ======================================================== cámara y asistente
    def open_wizard(self, step: int = 0) -> None:
        from .wizard import SetupWizard
        if step == 2 and self.s.source != "cam":
            self.set_source("cam", quiet=True)
        self.wizard = SetupWizard(self, step)
        self.wizard.open()

    def wizard_closed(self) -> None:
        self.wizard = None
        self.s.welcomed = True
        self._save()
        self.banner.setVisible(False)
        if not self.session:
            self.release_camera()

    def ensure_camera(self) -> None:
        if self.cam is None:
            self.cam = CameraWorker(self.s.camera_index, self.cal)
            self.cam.frame.connect(self._frame)
            self.cam.status.connect(self.cam_status.setText)
            self.cam.failed.connect(self._cam_failed)
            self.cam_status.setText("Abriendo la cámara…")
            self.cam.start()

    def release_camera(self) -> None:
        if self.cam:
            self.cam.stop()
            self.cam = None
        self.preview.clear()
        self.preview.setText("Cámara apagada")
        self.cam_status.setText("Cámara apagada.")

    def _frame(self, img: QImage) -> None:
        if self.camcard.isVisible():
            self.preview.setPixmap(QPixmap.fromImage(img))
        if self.wizard:
            self.wizard.frame(img)

    def _cam_failed(self, msg: str) -> None:
        self.cam = None
        if self.wizard:
            self.wizard.camera_failed(msg)
        else:
            self.toasts.show_toast("No podemos usar la cámara", msg, RED, 9000)
        if self.session:
            self._end()

    def calibrate(self, dist_cm: float) -> bool:
        cal = self.cam.calibrate(dist_cm) if self.cam else None
        if cal is None:
            self.toasts.show_toast("No te vemos", "Colócate frente a la cámara y vuelve a intentarlo.", RED)
            return False
        self.cal = cal
        self.store.save_calibration(cal)
        self._sync_settings()
        self.toasts.show_toast("Calibración guardada", f"Ya sabemos cómo te sientas a {cal['distance_cm']:g} cm "
                               "y cuál es tu posición «de frente».", TEAL)
        return True

    def start_from_wizard(self) -> None:
        self._go(0)
        if self.session:
            self._end()
        self._begin()

    # ======================================================== demostración
    def _sync_sliders(self) -> None:
        for key, (sl, out, unit) in self.sliders.items():
            sl.blockSignals(True)
            sl.setValue(int(getattr(self.sim, key)))
            sl.blockSignals(False)
            out.setText(f"{int(getattr(self.sim, key))}{unit}")

    def _scenario(self, key: str, checked: bool) -> None:
        now, sim = time.monotonic(), self.sim
        if key == "ok":
            sim.normal()
            sim.d, sim.l, sim.p, sim.yaw, sim.roll = 64.0, 58.0, 86.0, 0.0, 0.0
            for b in self.chip_btns.values():
                b.setChecked(False)
        elif key == "near":
            sim.d = 42.0
        elif key == "dark":
            sim.l = 18.0
        elif key == "slouch":
            sim.p = 40.0
        elif key == "side":
            sim.yaw = 0.0 if sim.yaw > 20 else 35.0
        elif key == "tilt":
            sim.roll = 0.0 if sim.roll > 10 else 20.0
        elif key == "away":
            sim.away = checked
        elif key == "drowsy":
            sim.drowsy = checked
        elif key == "sleep":
            sim.sleep_since = now if checked else None
        elif key == "yawn":
            sim.yawns.append(now)
        elif key == "nod":
            sim.nods.append(now)
        elif key.startswith("m_"):
            sim.mood = key[2:] if checked else "calm"
            for k, b in self.chip_btns.items():
                if k.startswith("m_") and k != key:
                    b.setChecked(False)
        self._sync_sliders()
        if not self.session:
            self.toasts.show_toast("Empieza una sesión", "Pulsa «Empezar sesión» para ver cómo responde Fokus.",
                                   TEAL, 3500)

    # ======================================================== sesión
    def _toggle(self) -> None:
        self._end() if self.session else self._begin()

    def _begin(self) -> None:
        if self.s.source == "cam":
            self.ensure_camera()
        self.session = Session(self.store, self.s, SOURCE_MODES[self.s.source], datetime.now())
        self.last = None
        self._render_now()
        self._render_alerts()

    def _end(self) -> None:
        if self.session:
            summary = self.session.end(datetime.now())
            if summary["saved"]:
                self.toasts.show_toast("Sesión guardada", f"{dur(summary['duration_s'])} · {summary['alerts']} "
                                       "avisos. Tienes el resumen en «Mi semana».", TEAL, 5000)
            self.session = None
        if not self.wizard:
            self.release_camera()
        self.last = None
        self._render_now()
        self._render_alerts()
        self._refresh_stats()

    def _pause(self) -> None:
        if self.session:
            self.session.paused = not self.session.paused
            self._render_now()

    def _skip(self) -> None:
        ses = self.session
        if not ses:
            return
        if ses.pomo.phase == "work":
            ses.pomo.phase, ses.pomo.left = "break", ses.pomo.break_s
            self.toasts.show_toast("Descanso", f"Buen momento para levantarte. Volvemos en {self.s.break_min} min.",
                                   VIOLET)
        else:
            ses.pomo.phase, ses.pomo.left = "work", ses.pomo.work_s
        self._render_pomo()

    def _dnd(self) -> None:
        now = time.monotonic()
        if self.dnd_until > now:
            self.dnd_until = 0.0
            self.toasts.show_toast("Avisos activados", "Volvemos a avisarte con normalidad.", TEAL, 3500)
        else:
            self.dnd_until = now + 30 * 60
            until = datetime.now() + timedelta(minutes=30)
            self.toasts.show_toast("No molestar", f"Hasta las {until:%H:%M} solo te avisaremos si parece que te "
                                   "duermes.", TEAL, 4500)
        if self.session:
            self.session.rules.dnd_until = self.dnd_until
        self._render_alerts()
        self._render_now()

    def _ack(self, idx: int) -> None:
        if self.session and 0 <= idx < len(self.session.alerts):
            k, at = self.session.alerts[idx][:2]
            self.session.alerts[idx] = (k, at, True)
        self._render_alerts()

    def _mute(self, key: str) -> None:
        if not self.session:
            return
        self.session.rules.mute(key, time.monotonic() + 15 * 60)
        until = datetime.now() + timedelta(minutes=15)
        self.toasts.show_toast("Aviso silenciado", f"{ALERTS[key][0]}: no te avisaremos hasta las {until:%H:%M}.",
                               TEAL, 4000)
        self._render_alerts()

    def _tick(self) -> None:
        if not self.session or self.session.paused:
            return
        now, wall = time.monotonic(), datetime.now()
        self.session.rules.dnd_until = self.dnd_until
        r = self.cam.snapshot(now) if self.cam else self.sim.read(now)
        res = self.session.tick(r, now, wall)
        self.last = (res, r)
        self.payload.setPlainText("POST /api/v1/readings\n" + json.dumps(res.payload, indent=2, ensure_ascii=False))
        for k in res.raised:
            self._notify(k)
        if res.returned_after:
            self.toasts.show_toast("Bienvenido de vuelta", f"Has estado fuera {dur(res.returned_after)}.", TEAL)
        if res.break_over:
            self.toasts.show_toast("Fin del descanso", "Vuelve cuando quieras: empieza otro bloque de concentración.",
                                   TEAL)
        self.chart.update_data(self.session.series, self.s.min_dist)
        self._render_now()
        if self.stack.currentIndex() == 1 and self.session.sec % 10 == 0:
            self._refresh_stats()

    # ======================================================== pintar «Ahora»
    def _wait(self, key: str) -> str:
        if not self.session:
            return ""
        st = self.session.rules.state.get(key)
        w = self.session.rules.watching(key, time.monotonic())
        if w is None or st is None:
            return ""
        return f" Avisamos en {max(0, round(st.persist - w))} s."

    def _checks(self) -> dict[str, tuple[str, str, str, str, float | None]]:
        s = self.s
        out = {k: ("off", "Sin datos", "–", "", None) for k in self.tiles}
        if not self.session or not self.last:
            return out
        res, r = self.last
        p = res.payload
        d, lt, ps = p["distanceCm"], p["lightEstimate"], p["postureScore"]
        if d is not None:
            ok = d >= s.min_dist
            out["dist"] = ("ok" if ok else "warn", "Bien" if ok else "Corrige", f"{round(d)} cm",
                           ("Buena distancia." if ok else f"Demasiado cerca: ideal más de {s.min_dist:g} cm.")
                           + self._wait("dist"), (d - 30) / 60)
        elif res.away:
            out["dist"] = ("off", "Sin datos", "–", "No te vemos.", None)
        if lt is not None:
            ok = lt >= s.min_light
            back = bool(p["qualityFlags"].get("backlit"))
            word = ("Contraluz" if back else "Poca luz") if not ok else "Luz justa" if lt < s.min_light + 20 else "Buena luz"
            hint = ("La luz te viene de detrás y la cara sale oscura. " if back else "") + f"Nivel {lt} de 100."
            out["light"] = ("ok" if ok else "warn", "Bien" if ok else "Corrige", word,
                            hint + self._wait("light"), lt / 100)
        if ps is not None:
            ok = ps >= s.pos_min
            out["post"] = ("ok" if ok else "warn", "Bien" if ok else "Corrige", "Espalda recta" if ok else "Te encorvas",
                           ("Cabeza y hombros en su sitio." if ok else "Endereza la espalda y sube la cabeza.")
                           + self._wait("post"), ps / 100)
        if res.head:
            key, bad, text, hint = res.head
            out["head"] = ("warn" if bad else "ok", "Corrige" if bad else "Bien" if key == "front" else "Atención",
                           text, hint + self._wait("head"), None)
        elif s.source == "esp":
            out["head"] = ("off", "Sin datos", "–", "Los sensores no pueden ver tu cabeza.", None)
        f = r.fatigue
        if f is not None and f.calib_left:
            out["fatigue"] = ("off", "Aprendiendo", "Calibrando", f"Mira a la pantalla con normalidad {f.calib_left} s.",
                              None)
        elif p["fatigueScore"] is not None:
            sc = p["fatigueScore"]
            sl = p["eyesClosedSec"] >= s.sleep_s
            state = "bad" if sl or sc >= s.fat_max else "warn" if sc >= 30 else "ok"
            pill = "¡Alerta!" if sl else "Corrige" if sc >= s.fat_max else "Atención" if sc >= 30 else "Bien"
            word = "¡Despierta!" if sl else {"Atento": "Despierto"}.get(fatigue_level(sc), fatigue_level(sc))
            out["fatigue"] = (state, pill, word, ("Por " + " y ".join(res.why) + ".") if res.why
                              else "Sin señales de cansancio.", 1 - sc / 100)
        elif s.source == "esp":
            out["fatigue"] = ("off", "Sin datos", "–", "Los sensores no pueden ver tus ojos.", None)
        lab = p["moodLabel"]
        if res.mood_calib:
            out["mood"] = ("off", "Aprendiendo", "Calibrando",
                           f"Pon cara normal, sin gestos, {res.mood_calib} s.", None)
        elif lab:
            tense = lab == "tense"
            pill = "Atención" if tense else "Ánimo bajo" if lab == "low" else "Bien"
            out["mood"] = ("warn" if tense or lab == "low" else "ok", pill, MOODS[lab][0],
                           MOODS[lab][1] + (self._wait("mood") if tense else ""), p["moodValence"] / 100)
        elif s.source == "esp":
            out["mood"] = ("off", "Sin datos", "–", "Los sensores no pueden ver tu cara.", None)
        elif res.away:
            out["mood"] = ("off", "Sin datos", "–", "No te vemos.", None)
        return out

    def _overall(self, cs) -> tuple[str, str, str, str]:
        s, ses = self.s, self.session
        if not ses:
            return ("idle", "▶", "Listo para empezar", "Pulsa «Empezar sesión» y trabaja con normalidad. Fokus te "
                                                       "avisará solo cuando algo necesite tu atención.")
        if ses.paused:
            return ("idle", "❚❚", "Sesión en pausa", "No medimos ni avisamos. Pulsa «Seguir» cuando vuelvas.")
        if not self.last:
            return ("idle", "▶", "Empezando…", "En un segundo verás cómo vas.")
        res, r = self.last
        p = res.payload
        if res.away:
            return ("idle", "○", "No estás en tu sitio", "Contamos este rato como pausa. Al volver seguimos donde "
                                                         "lo dejaste.")
        if p["eyesClosedSec"] is not None and p["eyesClosedSec"] >= s.sleep_s:
            return ("bad", "☾", ALERTS["sleep"][1], ALERTS["sleep"][2])
        if ses.pomo.phase == "break":
            return ("info", "☕", "Estás en tu descanso", "Aléjate de la pantalla y mueve el cuerpo. Te avisamos "
                                                         "cuando toque volver.")
        bad = [k for k in ("fatigue", "post", "head", "dist", "light") if cs[k][0] in ("warn", "bad")]
        ms = ses.rules.state.get("mood")
        if p.get("moodLabel") == "tense" and ms and ms.last and time.monotonic() - ms.last < 120:
            bad.append("mood")   # solo tras el aviso: el gesto tenso por sí solo no tapa lo demás
        if bad:
            k = bad[0]
            st = ses.rules.state.get(k)
            recent = st is not None and st.last is not None and time.monotonic() - st.last < 60
            tone = "bad" if cs[k][0] == "bad" or recent else "warn"
            title, desc = ALERTS[k][1], ALERTS[k][2]
            if k == "head" and res.head and res.head[0] == "tilt":
                title, desc = "Tienes la cabeza ladeada", "Endereza el cuello y mira la pantalla de frente."
            others = [ALERTS[x][0].lower() for x in bad[1:]]
            if others:
                desc += " También revisa: " + " y ".join(others) + "."
            return (tone, "!", title, desc)
        calib = r.fatigue is not None and r.fatigue.calib_left
        lab = p.get("moodLabel")
        mood = (" Se te ve algo desanimado: quizá te venga bien una pausa corta." if lab == "low"
                else f" Se te ve {MOODS[lab][0].lower()}." if lab else "")
        return ("ok", "✓", "Todo en orden", "Buena distancia, buena luz, buena postura y la cabeza de frente. "
                                            "Sigue así." + mood + (f" Estamos aprendiendo cómo son tus ojos "
                                                            f"({r.fatigue.calib_left} s)." if calib else ""))

    def _render_now(self) -> None:
        ses = self.session
        cs = self._checks()
        tone, glyph, title, desc = self._overall(cs)
        meta = []
        if ses:
            meta.append(f"Sesión de {dur(ses.sec)}")
            meta.append(f"En tu sitio el {round(ses.present_s / max(1, ses.sec) * 100)} % del tiempo")
            meta.append("● Cámara activa · nada sale de tu equipo" if self.s.source == "cam"
                        else SOURCE_TITLES[self.s.source])
            if self.dnd_until > time.monotonic():
                meta.append("Avisos silenciados")
        self.hero.set(tone, glyph, title, desc, "     ".join(meta))
        for k, tile in self.tiles.items():
            state, pill, value, hint, bar = cs[k]
            tile.set(state, pill, value, hint, bar)
        p = self.last[0].payload if (ses and self.last) else None
        if p and p["headYawDeg"] is not None:
            color = {"ok": TEAL, "warn": AMBER}.get(cs["head"][0], AMBER)
            self.tiles["head"].compass.set(p["headYawDeg"], p["headPitchDeg"], p["headRollDeg"], color,
                                           self.s.head_max)
        else:
            self.tiles["head"].compass.set(None, None, None, MUTE, self.s.head_max)
        lab = p["moodLabel"] if p else None
        self.tiles["mood"].face.set(lab, MOOD_COLORS.get(lab or "", MUTE))
        self._render_angles(p)
        on = ses is not None
        self.toggle_btn.setText("Terminar sesión" if on else "Empezar sesión")
        self.toggle_btn.setObjectName("" if on else "primary")
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)
        self.pause_btn.setVisible(on)
        self.pause_btn.setText("Seguir" if on and ses.paused else "Pausar")
        self._render_pomo()
        if self.cam and self.cam.has_model and self.last:
            res, r = self.last
            f, pl = r.fatigue, res.payload
            if not r.present:
                txt = "No vemos tu cara: cuenta como ausencia."
            elif pl["perclos"] is not None:
                txt = (f"Ojos: {pl['blinkRate']} parpadeos/min de {pl['blinkMs']} ms · párpados cerrados "
                       f"{pl['perclos']} % del último minuto · {pl['yawns5m']} bostezos · {pl['nods5m']} cabezadas")
                if f and f.valid < 0.6:
                    txt += " · miras fuera de la pantalla: esos momentos no cuentan"
            else:
                txt = ""
            self.cam_info.setText(txt)

    def _render_angles(self, p) -> None:
        def box(key: str, value: str) -> None:
            w = self.angles[key]
            w.setText(f"<span style='color:{MUTE}; font-size:12px; font-weight:700'>{w.property('name')}</span><br>"
                      f"<b style='font-size:17px'>{value}</b>")
        y = p and p["headYawDeg"]
        if not p or y is None:
            for k in self.angles:
                box(k, "–")
            return
        pi, ro = p["headPitchDeg"], p["headRollDeg"]
        box("yaw", f"{abs(y)}° " + ("izq." if y > 0 else "der." if y < 0 else ""))
        box("pitch", f"{abs(pi)}° " + ("abajo" if pi > 0 else "arriba" if pi < 0 else ""))
        box("roll", f"{abs(ro)}°")
        cy, cp = self.last[0].head_cam
        detail = f" <span style='color:{MUTE}'>(giro {cy:.0f}°" + (f", inclinación {cp:.0f}°" if cp else "") + ")</span>"
        box("cam", f"{p['headToCameraDeg']}°" + detail)

    def _render_pomo(self) -> None:
        s, ses = self.s, self.session
        if ses:
            tot = ses.pomo.work_s if ses.pomo.phase == "work" else ses.pomo.break_s
            left, brk = ses.pomo.left, ses.pomo.phase == "break"
        else:
            tot = left = s.pomo_min * 60
            brk = False
        self.ring.set(left / max(1, tot), mmss(left), "Descanso" if brk else "Concentración", VIOLET if brk else TEAL)
        at = datetime.now() + timedelta(seconds=left)
        if not ses:
            self.pomo_next.setText(f"Cuando empieces, te diremos cuándo toca descansar ({s.pomo_min} min de "
                                   f"concentración y {s.break_min} de descanso).")
        else:
            self.pomo_next.setText(f"Vuelta a la concentración a las {at:%H:%M}." if brk
                                   else f"Próximo descanso a las {at:%H:%M}.")
        self.skip_btn.setEnabled(bool(ses))
        self.skip_btn.setText("Volver ya" if brk else "Descansar ahora")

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
        now = time.monotonic()
        items = []
        if self.session:
            for i, a in enumerate(self.session.alerts):
                k, at = a[0], a[1]
                if len(a) > 2 and a[2]:
                    continue
                mute = None
                if k not in ("sleep", "brk"):
                    until = self.session.rules.muted.get(k, 0)
                    mute = ("Silenciado " + f"{round((until - now) / 60)} min") if until > now else "Silenciar 15 min"
                items.append((i, k, ALERTS[k][1], ALERTS[k][2], f"{at:%H:%M}", mute))
                if len(items) == 5:
                    break
        self.alert_list.set_items(items, "Nada que atender. Te avisaremos si algo cambia." if self.session
                                  else "Aquí verás los avisos de la sesión.")
        self.dnd_btn.setText("Reactivar avisos" if self.dnd_until > now else "No molestar 30 min")

    # ======================================================== Mi semana
    def _refresh_stats(self) -> None:
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        start = today - timedelta(days=6)
        rows = self.store.sessions_since(start)
        tot = sum(r["duration_s"] for r in rows)
        n_alerts = sum(sum(r["counts"].values()) for r in rows)

        def wavg(key: str) -> float | None:
            v = [r for r in rows if r.get(key) is not None and r["duration_s"]]
            w = sum(r["duration_s"] for r in v)
            return sum(r[key] * r["duration_s"] for r in v) / w if w else None

        with_pres = [r for r in rows if r["present_s"] is not None]
        pres_tot = sum(r["duration_s"] for r in with_pres)
        pres = round(sum(r["present_s"] for r in with_pres) / pres_tot * 100) if pres_tot else None
        days = []
        for i in range(7):
            d0 = start + timedelta(days=i)
            day_rows = [r for r in rows if d0 <= r["start"] < d0 + timedelta(days=1)]
            counts = {k: sum(r["counts"].get(k, 0) for r in day_rows) for k in ALERTS}
            name = "hoy" if i == 6 else WEEKDAYS[d0.weekday()]
            days.append((d0, name, counts, sum(r["duration_s"] for r in day_rows)))
        by = sorted(((k, sum(r["counts"].get(k, 0) for r in rows)) for k in ALERTS if k != "brk"),
                    key=lambda x: -x[1])
        worst = by[0] if by and by[0][1] else None
        wday = max(days, key=lambda d: sum(d[2].values()))
        if not rows:
            self.in_t.setText("Aún no hay sesiones esta semana")
            self.in_d.setText("Empieza una sesión desde «Ahora»: se guarda sola cada 10 segundos y aquí verás tu "
                              "resumen.")
        else:
            self.in_t.setText(f"Tu punto débil esta semana: {ALERTS[worst[0]][0].lower()} ({worst[1]} "
                              f"{'aviso' if worst[1] == 1 else 'avisos'})" if worst
                              else "Semana impecable: ningún aviso de hábitos")
            txt = f"Has trabajado {dur(tot)}" + (f", el {pres} % en tu sitio" if pres is not None else "") + "."
            if sum(wday[2].values()):
                txt += f" El día con más avisos fue el {WEEKDAYS_LONG[wday[0].weekday()]}."
            self.in_d.setText(txt)

        def kpi(key: str, value: str, sub: str = "") -> None:
            self.kpis[key][0].setText(value)
            self.kpis[key][1].setText(sub)

        kpi("time", dur(tot) if tot else "0 min", f"{len(rows)} {'sesión' if len(rows) == 1 else 'sesiones'}")
        kpi("rate", f"{n_alerts / (tot / 3600):.1f}".replace(".", ",") if tot >= 60 else "–", "Cuanto menos, mejor")
        fav, dist, front, fat = wavg("fav"), wavg("avg_dist"), wavg("front_pct"), wavg("avg_fat")
        kpi("pos", "–" if fav is None else f"{round(fav)} %", "Del tiempo medido")
        kpi("dist", "–" if dist is None else f"{round(dist)} cm",
            f"Ideal: más de {self.s.min_dist:g} cm" if dist is None or dist < self.s.min_dist
            else f"Bien: más de {self.s.min_dist:g} cm")
        kpi("head", "–" if front is None else f"{round(front)} %", "Del tiempo medido")
        kpi("fat", "–" if fat is None else f"{round(fat)}", "De 0 (despierto) a 100")

        mix = {k: 0 for k in MOODS}
        for r in rows:
            for k, sec in (r.get("mood_mix") or {}).items():
                if k in mix:
                    mix[k] += sec
        mtot = sum(mix.values())
        parts = [(MOODS[k][0], mix[k] / mtot, MOOD_COLORS[k]) for k in MOOD_ORDER if mtot and mix[k]]
        self.mood_mix.update_data(parts)
        self.mood_leg.setText("   ".join(f"<span style='color:{c}'>■</span> {n} {round(fr * 100)} %"
                                         for n, fr, c in parts) or "Aún no hay datos de ánimo: usa la cámara.")
        mood = wavg("avg_mood")
        top = max(mix, key=lambda k: mix[k]) if mtot else None
        self.mood_kpi.setText((f"Sobre todo: {MOODS[top][0].lower()}" if top else "")
                              + (f" · ánimo medio {round(mood)}/100" if mood is not None else ""))

        colors = {k: v[3] for k, v in ALERTS.items()}
        self.bars.update_data([(n, c) for _, n, c, _ in days], colors)
        self.tbars.update_data([(n, {"t": sec}) for _, n, _, sec in days], {"t": TEAL})

        while self.tips.count():
            w = self.tips.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        top = [x for x in by if x[1]][:3]
        tips = [(f"{ALERTS[k][0]} · {n} {'aviso' if n == 1 else 'avisos'}", TIPS[k]) for k, n in top] or \
               [("Sin nada que corregir", "Mantén tus pausas: son lo que más ayuda a largo plazo.")]
        for t, d in tips:
            lb = label(f"<b>{t}</b><br><span style='color:{MUTE}'>{d}</span>", wrap=True)
            lb.setStyleSheet("background: #eef3f7; border-radius: 10px; padding: 10px 12px;")
            self.tips.addWidget(lb)

        info, mins = self.store.last_session_minutes()
        self.line.update_data(mins)
        if info:
            st = info["start"]
            self.last_s.setText(f"{WEEKDAYS_LONG[st.weekday()].capitalize()} {st:%d/%m}, {st:%H:%M} · "
                                f"{dur(info['duration_s'])}" + (" · en curso" if info["live"] else ""))
        else:
            self.last_s.setText("Aquí verás tu última sesión cuando dure al menos 2 minutos.")

        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            tag = "  · ejemplo" if r["sample"] else "  · en curso" if r["live"] else ""
            vals = [f"{WEEKDAYS[r['start'].weekday()]} {r['start']:%d/%m %H:%M}{tag}",
                    SOURCE_SHORT.get(r["source"], r["source"]), dur(r["duration_s"]), str(sum(r["counts"].values())),
                    "–" if r["fav"] is None else f"{round(r['fav'])} %",
                    "–" if r["avg_dist"] is None else f"{round(r['avg_dist'])} cm",
                    "–" if r["front_pct"] is None else f"{round(r['front_pct'])} %",
                    MOODS[r["top_mood"]][0] if r.get("top_mood") in MOODS else "–"]
            for j, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if j >= 2:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if j == 0 and (r["sample"] or r["live"]):
                    it.setForeground(QColor(AMBER if r["sample"] else TEAL))
                self.table.setItem(i, j, it)
        has = self.store.has_samples()
        self.clear_btn.setVisible(has)
        self.sample_note.setVisible(has)

    def _clear_samples(self) -> None:
        self.store.delete_samples()
        self._refresh_stats()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Guardar mis datos", "fokus-sesiones.csv", "CSV (*.csv)")
        if path:
            n = self.store.export_csv(path)
            self.toasts.show_toast("Datos guardados", f"{n} sesiones en {path}", TEAL, 5000)

    def _wipe(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("Borrar historial")
        box.setText("¿Borrar todo el historial?")
        box.setInformativeText("Se eliminarán todas las sesiones y avisos guardados en este equipo. "
                               "No se puede deshacer.")
        yes = box.addButton("Borrar", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is yes:
            if self.session:
                self._end()
            self.store.delete_all()
            self._refresh_stats()
            self.toasts.show_toast("Historial borrado", "Empezamos de cero.", TEAL, 4000)

    # ======================================================== ventana
    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self.toasts.place()

    def closeEvent(self, e) -> None:
        self._end()
        super().closeEvent(e)
