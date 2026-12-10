"""Piezas de la interfaz: tarjetas, gráficas dibujadas a mano y avisos emergentes."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QLabel, QProgressBar, QVBoxLayout, QWidget

INK = "#10263b"
MUTE = "#5d7080"
LINE = "#dde6ed"
TEAL = "#0f9a91"
ORANGE = "#e0912a"
RED = "#d14f4f"
REDBG = "#fde9e9"
BG = "#f2f6f9"
SIDE = "#0f2c45"

STYLE = f"""
QWidget {{ color: {INK}; font-size: 14px; }}
QMainWindow, QWidget#page, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {BG}; }}
QFrame#side {{ background: {SIDE}; }}
QFrame#side QLabel {{ color: #8fa9bf; font-size: 12px; }}
QFrame#side QLabel#logo {{ color: white; font-size: 26px; font-weight: 800; }}
QFrame#side QPushButton {{ color: #c9d8e5; background: transparent; border: none; text-align: left;
    padding: 10px 12px; border-radius: 8px; font-weight: 600; }}
QFrame#side QPushButton:hover {{ background: rgba(255,255,255,0.08); }}
QFrame#side QPushButton:checked {{ background: #1f4a6b; color: white; }}
QFrame#card {{ background: white; border: 1px solid {LINE}; border-radius: 12px; }}
QLabel#h1 {{ font-size: 28px; font-weight: 800; }}
QLabel#h2 {{ font-size: 15px; font-weight: 700; }}
QLabel#muted {{ color: {MUTE}; font-size: 12px; }}
QLabel#chip {{ background: #e1f5f2; color: {TEAL}; border-radius: 11px; padding: 4px 12px; font-weight: 600; }}
QLabel#chip[state="off"] {{ background: {LINE}; color: {MUTE}; }}
QLabel#chip[state="warn"] {{ background: #fff2e0; color: {ORANGE}; }}
QPushButton {{ background: white; border: 1px solid {LINE}; border-radius: 8px; padding: 8px 14px;
    font-weight: 600; min-height: 22px; }}
QPushButton:hover {{ border-color: #b9c8d4; }}
QPushButton:checked {{ background: #eee9fb; border-color: #6a4cc0; color: #6a4cc0; }}
QPushButton#primary {{ background: {TEAL}; border-color: {TEAL}; color: white; }}
QPushButton#danger {{ color: {RED}; }}
QPlainTextEdit {{ font-family: Menlo, Consolas, "DejaVu Sans Mono", monospace; font-size: 12px;
    background: {BG}; border: none; border-radius: 8px; padding: 6px; }}
QSpinBox, QDoubleSpinBox {{ background: {BG}; border: 1px solid {LINE}; border-radius: 6px; padding: 4px 6px;
    min-width: 80px; }}
QRadioButton {{ padding: 6px 0; }}
QTableWidget {{ background: white; border: none; gridline-color: {LINE}; }}
QHeaderView::section {{ background: white; border: none; border-bottom: 1px solid {LINE};
    color: {MUTE}; font-size: 12px; font-weight: 700; padding: 6px; }}
QProgressBar {{ background: {LINE}; border: none; border-radius: 3px; max-height: 6px; }}
"""


def card() -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(16, 14, 16, 16)
    lay.setSpacing(8)
    return f, lay


def label(text: str = "", name: str | None = None, wrap: bool = False) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


def repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)


class KpiCard(QFrame):
    def __init__(self, title: str, accent: str = TEAL, meter: bool = False):
        super().__init__()
        self.setObjectName("kpi")
        self.accent = accent
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 14)
        lay.setSpacing(2)
        t = label(title, "muted")
        t.setStyleSheet("font-weight: 700;")
        self.value = label("–")
        self.value.setStyleSheet("font-size: 30px; font-weight: 800;")
        self.sub = label("", "muted", wrap=True)
        lay.addWidget(t)
        lay.addWidget(self.value)
        lay.addWidget(self.sub)
        self.meter = None
        if meter:
            self.meter = QProgressBar()
            self.meter.setRange(0, 100)
            self.meter.setTextVisible(False)
            lay.addWidget(self.meter)
        lay.addStretch(1)
        self._bad = None
        self.set_bad(False)

    def set_bad(self, bad: bool) -> None:
        if bad == self._bad:
            return
        self._bad = bad
        self.setStyleSheet(
            f"QFrame#kpi {{ background: {REDBG if bad else 'white'}; border: 1px solid {LINE};"
            f" border-left: 4px solid {RED if bad else self.accent}; border-radius: 12px; }}")

    def set(self, value: str, sub: str, bad: bool = False) -> None:
        self.value.setText(value)
        self.sub.setText(sub)
        self.set_bad(bad)

    def set_meter(self, v: float, color: str) -> None:
        if self.meter is not None:
            self.meter.setValue(int(max(0, min(100, v))))
            self.meter.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; border-radius: 3px; }}")


class DistanceChart(QWidget):
    """Distancia de los últimos 3 minutos, con el umbral y la zona de riesgo."""

    LO, HI, N = 20, 110, 180

    def __init__(self):
        super().__init__()
        self.series: list[float | None] = []
        self.threshold = 60.0
        self.setMinimumHeight(260)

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
        small.setPointSize(10)
        p.setFont(small)
        for v in (40, 60, 80, 100):
            p.setPen(QPen(QColor(LINE), 1))
            p.drawLine(QPointF(ml, y(v)), QPointF(w - mr, y(v)))
            p.setPen(QColor(MUTE))
            p.drawText(QRectF(0, y(v) - 8, ml - 8, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(v))
        pen = QPen(QColor(ORANGE), 2, Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.drawLine(QPointF(ml, y(self.threshold)), QPointF(w - mr, y(self.threshold)))
        bold = QFont(small)
        bold.setBold(True)
        p.setFont(bold)
        p.drawText(QPointF(ml + 8, y(self.threshold) - 6), f"Umbral {self.threshold:g} cm")

        path = QPainterPath()
        pen_down = False
        last = None
        for i, v in enumerate(self.series):
            if v is None:
                pen_down = False
                continue
            pt = QPointF(x(i), y(v))
            if pen_down:
                path.lineTo(pt)
            else:
                path.moveTo(pt)
            pen_down = True
            last = pt
        p.setPen(QPen(QColor(TEAL), 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        if last is not None:
            p.setBrush(QColor(TEAL))
            p.setPen(QPen(QColor("white"), 2))
            p.drawEllipse(last, 5, 5)
        p.setFont(small)
        p.setPen(QColor(MUTE))
        p.drawText(QPointF(ml, h - 6), "hace 3 min")
        p.drawText(QRectF(w - mr - 80, h - 20, 80, 16), Qt.AlignmentFlag.AlignRight, "ahora")
        if not self.series:
            p.drawText(QRectF(ml, mt, pw, ph), Qt.AlignmentFlag.AlignCenter, "Inicia una sesión para ver la distancia")


class BarsChart(QWidget):
    """Alertas por día, apiladas por tipo."""

    def __init__(self):
        super().__init__()
        self.days: list[tuple[str, dict[str, int]]] = []
        self.colors: dict[str, str] = {}
        self.setMinimumHeight(240)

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
        gap = 12
        bw = (w - gap * (n - 1)) / n
        mx = max([4] + [sum(c.values()) for _, c in self.days])
        f = QFont()
        f.setPointSize(10)
        p.setFont(f)
        for i, (name, counts) in enumerate(self.days):
            x0 = i * (bw + gap)
            yb = h - bottom
            for k, v in counts.items():
                if not v:
                    continue
                hh = (h - top - bottom) * v / mx
                p.setBrush(QColor(self.colors.get(k, MUTE)))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(QRectF(x0, yb - hh, bw, hh - 2), 3, 3)
                yb -= hh
            p.setPen(QColor(MUTE))
            fb = QFont(f)
            fb.setBold(True)
            p.setFont(fb)
            p.drawText(QRectF(x0, yb - 18, bw, 16), Qt.AlignmentFlag.AlignCenter, str(sum(counts.values())))
            p.setFont(f)
            p.drawText(QRectF(x0, h - 18, bw, 16), Qt.AlignmentFlag.AlignCenter, name)


class Toasts(QWidget):
    """Avisos que aparecen abajo a la derecha de la ventana y se van solos."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(8)
        self.lay.addStretch(1)
        self.resize(360, 400)

    def place(self) -> None:
        par = self.parentWidget()
        self.move(par.width() - self.width() - 16, par.height() - self.height() - 16)
        self.raise_()

    def show_toast(self, title: str, body: str, accent: str = ORANGE, ms: int = 6000) -> None:
        t = QLabel(f"<b>{title}</b><br>{body}")
        t.setWordWrap(True)
        t.setStyleSheet(f"background: {SIDE}; color: white; border-left: 5px solid {accent};"
                        " border-radius: 10px; padding: 12px 14px; font-size: 13px;")
        self.lay.addWidget(t)
        self.place()
        self.show()
        QTimer.singleShot(ms, t.deleteLater)
