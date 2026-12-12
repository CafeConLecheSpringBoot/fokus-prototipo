"""Piezas de la interfaz: tarjetas, comprobaciones, gráficas dibujadas a mano y avisos.

Mismo lenguaje visual que la versión web: una frase de estado arriba, comprobaciones con palabras
(no cifras) y los detalles técnicos plegados.
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton,
                               QSizePolicy, QToolButton, QVBoxLayout, QWidget)

INK = "#10263b"
MUTE = "#566b7c"
LINE = "#dde6ed"
TEAL = "#0c8f86"
TEALBG = "#e2f5f2"
AMBER = "#b86e0b"
AMBG = "#fff3e1"
RED = "#c43d3d"
REDBG = "#fdeaea"
VIOLET = "#6a4cc0"
VIBG = "#efeafc"
NAVY = "#2a4a68"
SOFT = "#eef3f7"
BG = "#f3f6f9"
SIDE = "#0f2c45"
ORANGE = AMBER  # compatibilidad

TONES = {"ok": (TEAL, TEALBG), "warn": (AMBER, AMBG), "bad": (RED, REDBG), "info": (VIOLET, VIBG),
         "idle": (NAVY, SOFT), "off": (MUTE, SOFT)}

STYLE = f"""
QWidget {{ color: {INK}; font-size: 14px; }}
QMainWindow, QDialog, QWidget#page, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {BG}; }}
QDialog {{ background: white; }}
QFrame#side {{ background: {SIDE}; }}
QFrame#side QLabel {{ color: #9fb6ca; font-size: 12px; }}
QFrame#side QLabel#logo {{ color: white; font-size: 26px; font-weight: 800; }}
QFrame#side QPushButton {{ color: #c9d8e5; background: transparent; border: none; text-align: left;
    padding: 11px 12px; border-radius: 10px; font-weight: 600; font-size: 15px; }}
QFrame#side QPushButton:hover {{ background: rgba(255,255,255,0.08); }}
QFrame#side QPushButton:checked {{ background: #1f4a6b; color: white; }}
QFrame#card {{ background: white; border: 1px solid {LINE}; border-radius: 14px; }}
QFrame#demo {{ background: white; border: 1px dashed #b9c8d4; border-radius: 14px; }}
QFrame#banner {{ background: {TEALBG}; border: 1px solid #a9ddd6; border-radius: 12px; }}
QLabel#h1 {{ font-size: 28px; font-weight: 800; }}
QLabel#h2 {{ font-size: 16px; font-weight: 700; }}
QLabel#big {{ font-size: 24px; font-weight: 800; }}
QLabel#value {{ font-size: 20px; font-weight: 800; }}
QLabel#kpi {{ font-size: 28px; font-weight: 800; }}
QLabel#muted {{ color: {MUTE}; font-size: 13px; }}
QLabel#small {{ color: {MUTE}; font-size: 12px; font-weight: 700; }}
QLabel#pill {{ background: {SOFT}; color: {MUTE}; border-radius: 10px; padding: 2px 9px; font-size: 12px;
    font-weight: 700; }}
QLabel#pill[state="ok"] {{ background: {TEALBG}; color: {TEAL}; }}
QLabel#pill[state="warn"] {{ background: {AMBG}; color: {AMBER}; }}
QLabel#pill[state="bad"] {{ background: {REDBG}; color: {RED}; }}
QPushButton {{ background: white; border: 1px solid {LINE}; border-radius: 10px; padding: 8px 16px;
    font-weight: 600; min-height: 22px; }}
QPushButton:hover {{ border-color: #b9c8d4; }}
QPushButton:disabled {{ color: #9aa9b8; }}
QPushButton#primary {{ background: {TEAL}; border-color: {TEAL}; color: white; }}
QPushButton#primary:disabled {{ background: #8fcfc9; border-color: #8fcfc9; }}
QPushButton#ghost {{ background: transparent; border-color: transparent; color: {TEAL}; padding: 8px 8px; }}
QPushButton#danger {{ color: {RED}; }}
QPushButton#dangerfill {{ background: {RED}; border-color: {RED}; color: white; }}
QPushButton#chip {{ border-radius: 17px; padding: 7px 14px; }}
QPushButton#chip:checked {{ background: {VIBG}; border-color: {VIOLET}; color: {VIOLET}; }}
QPushButton#opt {{ border: 2px solid {LINE}; border-radius: 14px; text-align: left; }}
QPushButton#opt:checked {{ border-color: {TEAL}; background: {TEALBG}; }}
QFrame#seg {{ background: {SOFT}; border-radius: 12px; }}
QFrame#seg QPushButton {{ background: transparent; border: none; border-radius: 9px; padding: 8px 16px; }}
QFrame#seg QPushButton:checked {{ background: white; color: {TEAL}; }}
QToolButton#fold {{ border: none; font-weight: 700; font-size: 15px; padding: 4px 0; }}
QToolButton#how {{ border: none; color: {TEAL}; font-weight: 600; font-size: 12px; padding: 0; }}
QPlainTextEdit {{ font-family: Menlo, Consolas, "DejaVu Sans Mono", monospace; font-size: 12px;
    background: {SOFT}; border: none; border-radius: 10px; padding: 6px; }}
QSpinBox, QDoubleSpinBox {{ background: {BG}; border: 1px solid {LINE}; border-radius: 8px; padding: 6px 8px;
    min-width: 80px; font-size: 15px; }}
QCheckBox {{ spacing: 10px; }}
QTableWidget {{ background: white; border: none; gridline-color: {LINE}; }}
QHeaderView::section {{ background: white; border: none; border-bottom: 1px solid {LINE};
    color: {MUTE}; font-size: 12px; font-weight: 700; padding: 6px; }}
QProgressBar {{ background: {LINE}; border: none; border-radius: 3px; max-height: 6px; }}
"""


def card(name: str = "card") -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName(name)
    lay = QVBoxLayout(f)
    lay.setContentsMargins(18, 16, 18, 18)
    lay.setSpacing(8)
    return f, lay


def label(text: str = "", name: str | None = None, wrap: bool = False) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


def button(text: str, name: str | None = None, slot: Callable | None = None) -> QPushButton:
    b = QPushButton(text)
    if name:
        b.setObjectName(name)
    if slot:
        b.clicked.connect(slot)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)


def set_state(w: QWidget, state: str) -> None:
    if w.property("state") != state:
        w.setProperty("state", state)
        repolish(w)


class Hero(QFrame):
    """Tarjeta de estado: una frase grande que responde «¿cómo voy?» y qué hacer."""

    def __init__(self):
        super().__init__()
        self.setObjectName("hero")
        h = QHBoxLayout(self)
        h.setContentsMargins(22, 20, 22, 20)
        h.setSpacing(18)
        self.icon = QLabel()
        self.icon.setFixedSize(68, 68)
        self.icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignTop)
        v = QVBoxLayout()
        v.setSpacing(4)
        self.title = label("", "big", wrap=True)
        self.desc = label("", wrap=True)
        self.desc.setStyleSheet("font-size: 16px;")
        self.meta = label("", "muted", wrap=True)
        v.addWidget(self.title)
        v.addWidget(self.desc)
        v.addSpacing(4)
        v.addWidget(self.meta)
        h.addLayout(v, 1)
        self._key = None

    def set(self, tone: str, glyph: str, title: str, desc: str, meta: str) -> None:
        if self._key != (tone, glyph):
            self._key = (tone, glyph)
            fg, bg = TONES[tone]
            self.setStyleSheet(f"QFrame#hero {{ background: white; border: 1px solid {LINE};"
                               f" border-left: 8px solid {fg}; border-radius: 14px; }}")
            self.icon.setStyleSheet(f"background: {bg}; color: {fg}; border-radius: 34px;"
                                    " font-size: 30px; font-weight: 800;")
            self.icon.setText(glyph)
        self.title.setText(title)
        self.desc.setText(desc)
        self.meta.setText(meta)


class HeadCompass(QWidget):
    """Hacia dónde apunta la cara: el punto se mueve con el giro y la inclinación, y rota con el ladeo."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(56, 56)
        self.v: tuple[float, float, float] | None = None
        self.color = LINE
        self.limit = 25.0

    def set(self, yaw: float | None, pitch: float | None, roll: float | None, color: str, limit: float) -> None:
        self.v = None if yaw is None else (yaw, pitch or 0.0, roll or 0.0)
        self.color, self.limit = color, limit
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QPointF(28, 28)
        p.setPen(QPen(QColor(LINE), 1))
        p.setBrush(QColor(SOFT))
        p.drawEllipse(c, 25, 25)
        p.drawLine(QPointF(28, 4), QPointF(28, 52))
        p.drawLine(QPointF(4, 28), QPointF(52, 28))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(LINE), 1, Qt.PenStyle.DashLine))
        r = self.limit / 45 * 17
        p.drawEllipse(c, r, r)
        if self.v is None:
            return
        yaw, pitch, roll = self.v
        cl = lambda v: max(-1.0, min(1.0, v))  # noqa: E731
        # el vídeo se ve en espejo: girar a tu izquierda mueve el punto a la izquierda
        pt = QPointF(28 - cl(yaw / 45) * 17, 28 + cl(pitch / 45) * 17)
        p.translate(pt)
        p.rotate(-roll)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.color))
        p.drawEllipse(QPointF(0, 0), 7.5, 9)
        p.setPen(QPen(QColor("white"), 1.6))
        p.drawLine(QPointF(-4, -2), QPointF(4, -2))


class MoodFace(QWidget):
    """Una carita que cambia de gesto con el ánimo detectado (cejas y boca)."""

    # (curva de la boca: + sonrisa / - tristeza, inclinación de cejas, ojos abiertos de más, boca abierta)
    SHAPES = {"happy": (6, 0, 0, 0), "calm": (1.5, 0, 0, 0), "focus": (0, 2.5, 0, 0), "tense": (-1.5, 4.5, 0, 0),
              "low": (-5, -3, 0, 0), "surprise": (0, -1, 1, 1)}

    def __init__(self):
        super().__init__()
        self.setFixedSize(56, 56)
        self.mood: str | None = None
        self.color = LINE

    def set(self, mood: str | None, color: str) -> None:
        self.mood, self.color = mood, color
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(LINE), 1))
        p.setBrush(QColor(SOFT))
        p.drawEllipse(QPointF(28, 28), 25, 25)
        if self.mood is None:
            return
        smile, brow, wide, opened = self.SHAPES.get(self.mood, self.SHAPES["calm"])
        p.setBrush(QColor(self.color))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(28, 28), 19, 19)
        white = QColor("white")
        p.setBrush(white)
        er = 3.2 if wide else 2.4
        p.drawEllipse(QPointF(21, 25), er, er)
        p.drawEllipse(QPointF(35, 25), er, er)
        pen = QPen(white, 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        # cejas: brow > 0 baja el centro (ceño), < 0 lo sube (tristeza / sorpresa)
        p.drawLine(QPointF(17, 19 - (3 if wide else 0)), QPointF(25, 19 + brow / 2 - (3 if wide else 0)))
        p.drawLine(QPointF(39, 19 - (3 if wide else 0)), QPointF(31, 19 + brow / 2 - (3 if wide else 0)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        if opened:
            p.setBrush(white)
            p.drawEllipse(QPointF(28, 36), 3.2, 4)
            return
        path = QPainterPath(QPointF(21, 35))
        path.quadTo(QPointF(28, 35 + smile), QPointF(35, 35))
        p.drawPath(path)


class CheckTile(QFrame):
    """Una comprobación: nombre, estado (Bien / Corrige…), valor en palabras, explicación y ayuda plegada."""

    def __init__(self, name: str, help_text: str, compass: bool = False, face: bool = False):
        super().__init__()
        self.setObjectName("card")
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(5)
        top = QHBoxLayout()
        top.addWidget(label(f"<b>{name}</b>"))
        top.addStretch(1)
        self.pill = label("Sin datos", "pill")
        top.addWidget(self.pill)
        v.addLayout(top)
        row = QHBoxLayout()
        self.value = label("–", "value", wrap=True)
        row.addWidget(self.value, 1)
        self.compass = HeadCompass() if compass else None
        if self.compass:
            row.addWidget(self.compass)
        self.face = MoodFace() if face else None
        if self.face:
            row.addWidget(self.face)
        v.addLayout(row)
        self.hint = label("", "muted", wrap=True)
        self.hint.setMinimumHeight(34)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignTop)
        v.addWidget(self.hint)
        self.bar = None
        if not compass:
            self.bar = QProgressBar()
            self.bar.setRange(0, 100)
            self.bar.setTextVisible(False)
            v.addWidget(self.bar)
        how = QToolButton()
        how.setObjectName("how")
        how.setText("¿Cómo se mide?")
        how.setCheckable(True)
        how.setCursor(Qt.CursorShape.PointingHandCursor)
        self.help = label(help_text, "muted", wrap=True)
        self.help.setVisible(False)
        how.toggled.connect(self.help.setVisible)
        v.addWidget(how, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(self.help)
        v.addStretch(1)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self._bar_color = None

    def set(self, state: str, pill: str, value: str, hint: str, bar: float | None = None) -> None:
        set_state(self.pill, state)
        self.pill.setText(pill)
        self.value.setText(value)
        self.hint.setText(hint)
        if self.bar is not None:
            color = {"ok": TEAL, "bad": RED}.get(state, AMBER)
            self.bar.setValue(0 if bar is None else int(max(0, min(1, bar)) * 100))
            if color != self._bar_color:
                self._bar_color = color
                self.bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; border-radius: 3px; }}")


class Ring(QWidget):
    """Anillo del Pomodoro con el tiempo restante en el centro."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(150, 150)
        self.frac, self.text, self.sub, self.color = 1.0, "25:00", "Concentración", TEAL

    def set(self, frac: float, text: str, sub: str, color: str) -> None:
        self.frac, self.text, self.sub, self.color = frac, text, sub, color
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(9, 9, 132, 132)
        p.setPen(QPen(QColor(LINE), 12))
        p.drawEllipse(r)
        pen = QPen(QColor(self.color), 12)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(r, 90 * 16, int(-360 * 16 * max(0.0, min(1.0, self.frac))))
        f = QFont()
        f.setPixelSize(30)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(INK))
        p.drawText(QRectF(0, 46, 150, 40), Qt.AlignmentFlag.AlignCenter, self.text)
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(QColor(MUTE))
        p.drawText(QRectF(0, 84, 150, 20), Qt.AlignmentFlag.AlignCenter, self.sub)


class Segmented(QFrame):
    """Grupo de opciones excluyentes con aspecto de interruptor segmentado."""

    changed = Signal(str)

    def __init__(self, options: list[tuple[str, str]]):
        super().__init__()
        self.setObjectName("seg")
        h = QHBoxLayout(self)
        h.setContentsMargins(4, 4, 4, 4)
        h.setSpacing(4)
        self.group = QButtonGroup(self)
        self.buttons: dict[str, QPushButton] = {}
        for key, text in options:
            b = button(text)
            b.setCheckable(True)
            b.setProperty("key", key)
            self.group.addButton(b)
            h.addWidget(b)
            self.buttons[key] = b
        self.group.buttonClicked.connect(lambda b: self.changed.emit(b.property("key")))
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

    def select(self, key: str | None) -> None:
        for k, b in self.buttons.items():
            b.setChecked(k == key)


class OptionCard(QPushButton):
    """Botón grande con título y explicación, para elegir una opción."""

    def __init__(self, title: str, desc: str):
        super().__init__()
        self.setObjectName("opt")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(2)
        for w in (label(f"<b>{title}</b>"), label(desc, "muted", wrap=True)):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            w.setStyleSheet("background: transparent;")
            v.addWidget(w)
        self.setMinimumHeight(84)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)


class Fold(QFrame):
    """Sección plegable (los detalles que no hacen falta a diario)."""

    def __init__(self, title: str, open_: bool = False):
        super().__init__()
        self.setObjectName("card")
        v = QVBoxLayout(self)
        v.setContentsMargins(18, 10, 18, 12)
        self.head = QToolButton()
        self.head.setObjectName("fold")
        self.head.setText(title)
        self.head.setCheckable(True)
        self.head.setChecked(open_)
        self.head.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.head.setArrowType(Qt.ArrowType.DownArrow if open_ else Qt.ArrowType.RightArrow)
        self.head.setCursor(Qt.CursorShape.PointingHandCursor)
        v.addWidget(self.head, 0, Qt.AlignmentFlag.AlignLeft)
        self.body = QWidget()
        self.body.setVisible(open_)
        self.lay = QVBoxLayout(self.body)
        self.lay.setContentsMargins(0, 6, 0, 0)
        v.addWidget(self.body)
        self.head.toggled.connect(self._toggle)

    def _toggle(self, on: bool) -> None:
        self.body.setVisible(on)
        self.head.setArrowType(Qt.ArrowType.DownArrow if on else Qt.ArrowType.RightArrow)


class AlertList(QWidget):
    """Avisos de la sesión con acciones: «Entendido» y «Silenciar 15 min»."""

    ack = Signal(int)
    mute = Signal(str)

    def __init__(self):
        super().__init__()
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(8)
        self._sig = None

    def set_items(self, items: list[tuple[int, str, str, str, str, str | None]], empty: str) -> None:
        """items: (índice, clave, título, recomendación, hora, texto del botón de silenciar o None)."""
        sig = (tuple(items), empty)
        if sig == self._sig:
            return
        self._sig = sig
        while self.lay.count():
            w = self.lay.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        if not items:
            e = label(f"<span style='color:{TEAL}; font-size:18px'>✓</span>&nbsp; {empty}", "muted", wrap=True)
            e.setStyleSheet("font-size: 14px;")
            self.lay.addWidget(e)
            return
        from ..model import ALERTS
        for idx, key, title, rec, at, mute_text in items:
            color = ALERTS[key][3]
            f = QFrame()
            f.setObjectName("al")
            f.setStyleSheet(f"QFrame#al {{ background: {SOFT}; border-left: 4px solid {color};"
                            " border-radius: 10px; }")
            v = QVBoxLayout(f)
            v.setContentsMargins(12, 10, 12, 10)
            v.setSpacing(3)
            top = QHBoxLayout()
            top.addWidget(label(f"<b>{title}</b>", wrap=True), 1)
            top.addWidget(label(at, "muted"))
            v.addLayout(top)
            v.addWidget(label(rec, "muted", wrap=True))
            acts = QHBoxLayout()
            acts.addStretch(1)
            b = button("Entendido")
            b.clicked.connect(lambda _=False, i=idx: self.ack.emit(i))
            acts.addWidget(b)
            if mute_text:
                m = button(mute_text, "ghost")
                m.clicked.connect(lambda _=False, k=key: self.mute.emit(k))
                acts.addWidget(m)
            v.addLayout(acts)
            self.lay.addWidget(f)


class DistanceChart(QWidget):
    """Distancia de los últimos 3 minutos, con el mínimo y la zona de riesgo."""

    LO, HI, N = 20, 110, 180

    def __init__(self):
        super().__init__()
        self.series: list[float | None] = []
        self.threshold = 60.0
        self.setMinimumHeight(240)

    def update_data(self, series, threshold: float) -> None:
        self.series = list(series)
        self.threshold = threshold
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        ml, mr, mt, mb = 40, 12, 12, 24
        pw, ph = w - ml - mr, h - mt - mb

        def x(i: int) -> float:
            return ml + pw * (i + self.N - len(self.series)) / (self.N - 1)

        def y(v: float) -> float:
            v = max(self.LO, min(self.HI, v))
            return mt + ph * (1 - (v - self.LO) / (self.HI - self.LO))

        p.fillRect(QRectF(ml, y(self.threshold), pw, y(self.LO) - y(self.threshold)), QColor(REDBG))
        small = QFont()
        small.setPixelSize(12)
        p.setFont(small)
        for v in (40, 60, 80, 100):
            p.setPen(QPen(QColor(LINE), 1))
            p.drawLine(QPointF(ml, y(v)), QPointF(w - mr, y(v)))
            p.setPen(QColor(MUTE))
            p.drawText(QRectF(0, y(v) - 8, ml - 8, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       str(v))
        p.setPen(QPen(QColor(AMBER), 2, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(ml, y(self.threshold)), QPointF(w - mr, y(self.threshold)))
        bold = QFont(small)
        bold.setBold(True)
        p.setFont(bold)
        p.drawText(QPointF(ml + 8, y(self.threshold) - 6), f"Mínimo {self.threshold:g} cm")
        path = QPainterPath()
        down = False
        for i, v in enumerate(self.series):
            if v is None:
                down = False
                continue
            pt = QPointF(x(i), y(v))
            path.lineTo(pt) if down else path.moveTo(pt)
            down = True
        p.setPen(QPen(QColor(TEAL), 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.setFont(small)
        p.setPen(QColor(MUTE))
        p.drawText(QPointF(ml, h - 6), "hace 3 min")
        p.drawText(QRectF(w - mr - 80, h - 20, 80, 16), Qt.AlignmentFlag.AlignRight, "ahora")
        if not self.series:
            p.drawText(QRectF(ml, mt, pw, ph), Qt.AlignmentFlag.AlignCenter, "Empieza una sesión para ver la distancia")


class BarsChart(QWidget):
    """Barras por día, apiladas por tipo, con el total encima."""

    def __init__(self, fmt: Callable[[float], str] = lambda v: str(int(v)), min_max: float = 4):
        super().__init__()
        self.days: list[tuple[str, dict[str, float]]] = []
        self.colors: dict[str, str] = {}
        self.fmt, self.min_max = fmt, min_max
        self.setMinimumHeight(210)

    def update_data(self, days, colors) -> None:
        self.days, self.colors = days, colors
        self.update()

    def paintEvent(self, _):
        if not self.days:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        top, bottom = 22, 24
        n = len(self.days)
        gap = 10
        bw = (w - gap * (n - 1)) / n
        mx = max([self.min_max] + [sum(c.values()) for _, c in self.days])
        f = QFont()
        f.setPixelSize(12)
        for i, (name, counts) in enumerate(self.days):
            x0 = i * (bw + gap)
            yb = h - bottom
            for k, v in counts.items():
                if not v:
                    continue
                hh = (h - top - bottom) * v / mx
                p.setBrush(QColor(self.colors.get(k, MUTE)))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(QRectF(x0, yb - hh, bw, max(1.0, hh - 2)), 3, 3)
                yb -= hh
            fb = QFont(f)
            fb.setBold(True)
            p.setFont(fb)
            p.setPen(QColor(MUTE))
            p.drawText(QRectF(x0 - 6, yb - 18, bw + 12, 16), Qt.AlignmentFlag.AlignCenter,
                       self.fmt(sum(counts.values())))
            p.setFont(fb if i == n - 1 else f)
            p.setPen(QColor(INK if i == n - 1 else MUTE))
            p.drawText(QRectF(x0 - 6, h - 18, bw + 12, 16), Qt.AlignmentFlag.AlignCenter, name)


class MoodMix(QWidget):
    """Barra apilada con el porcentaje de tiempo de cada ánimo."""

    def __init__(self):
        super().__init__()
        self.parts: list[tuple[str, float, str]] = []   # (nombre, fracción, color)
        self.setMinimumHeight(30)

    def update_data(self, parts: list[tuple[str, float, str]]) -> None:
        self.parts = parts
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), 8, 8)
        p.setClipPath(path)
        p.fillRect(QRectF(0, 0, w, h), QColor(SOFT))
        x = 0.0
        f = QFont()
        f.setPixelSize(12)
        f.setBold(True)
        p.setFont(f)
        for name, frac, color in self.parts:
            bw = w * frac
            p.fillRect(QRectF(x, 0, bw + 0.5, h), QColor(color))
            if bw > 44:
                p.setPen(QColor("white"))
                p.drawText(QRectF(x, 0, bw, h), Qt.AlignmentFlag.AlignCenter, f"{round(frac * 100)} %")
            x += bw


class LineChart(QWidget):
    """Series de 0 a 100 minuto a minuto (postura, cabeza de frente, cansancio, ánimo)."""

    SERIES = (("p", TEAL), ("h", NAVY), ("f", VIOLET), ("a", "#d0607a"))

    def __init__(self):
        super().__init__()
        self.mins: list[dict] = []
        self.setMinimumHeight(220)

    def update_data(self, mins: list[dict]) -> None:
        self.mins = mins
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        ml, mr, mt, mb = 34, 10, 10, 22
        f = QFont()
        f.setPixelSize(12)
        p.setFont(f)
        n = len(self.mins)
        if n < 2:
            p.setPen(QColor(MUTE))
            p.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter,
                       "Hace falta al menos 2 minutos de sesión para dibujarla.")
            return

        def x(i: int) -> float:
            return ml + (w - ml - mr) * i / (n - 1)

        def y(v: float) -> float:
            return mt + (h - mt - mb) * (1 - v / 100)

        for v in (0, 50, 100):
            p.setPen(QPen(QColor(LINE), 1))
            p.drawLine(QPointF(ml, y(v)), QPointF(w - mr, y(v)))
            p.setPen(QColor(MUTE))
            p.drawText(QRectF(0, y(v) - 8, ml - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       str(v))
        for key, color in self.SERIES:
            path = QPainterPath()
            down = False
            for i, m in enumerate(self.mins):
                v = m.get(key)
                if v is None:
                    down = False
                    continue
                pt = QPointF(x(i), y(v))
                path.lineTo(pt) if down else path.moveTo(pt)
                down = True
            p.setPen(QPen(QColor(color), 2.4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        p.setPen(QColor(MUTE))
        p.drawText(QPointF(ml, h - 5), f"{self.mins[0]['t']:%H:%M}")
        p.drawText(QRectF(w - mr - 60, h - 19, 60, 16), Qt.AlignmentFlag.AlignRight, f"{self.mins[-1]['t']:%H:%M}")


class Toasts(QWidget):
    """Avisos que aparecen abajo a la derecha de la ventana y se van solos."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(8)
        self.lay.addStretch(1)
        self.resize(370, 420)

    def place(self) -> None:
        par = self.parentWidget()
        self.move(par.width() - self.width() - 16, par.height() - self.height() - 16)
        self.raise_()

    def show_toast(self, title: str, body: str, accent: str = AMBER, ms: int = 6000) -> None:
        t = QLabel(f"<b style='font-size:15px'>{title}</b><br>{body}")
        t.setWordWrap(True)
        t.setStyleSheet(f"background: {SIDE}; color: white; border-left: 6px solid {accent};"
                        " border-radius: 12px; padding: 12px 14px; font-size: 14px;")
        self.lay.addWidget(t)
        self.place()
        self.show()
        QTimer.singleShot(ms, t.deleteLater)
