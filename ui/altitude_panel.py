"""
Altitude Panel — ROV Dashboard
Vertical gauge with digital display and warning threshold.
"""
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QPainter, QColor, QLinearGradient, QFont, QPen
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QProgressBar, QWidget, QSizePolicy
)


MAX_ALTITUDE = 3.0   # metres
WARN_THRESHOLD = 0.3  # metres


class AltitudeGauge(QWidget):
    """Custom vertical bar gauge with glow effect."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0.0       # 0.0 – 3.0 m
        self.setMinimumWidth(50)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def set_value(self, v: float):
        self._value = max(0.0, min(MAX_ALTITUDE, v))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        bar_x = w // 2 - 12
        bar_w = 24
        margin_y = 20

        # Background track
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#122a22"))
        p.drawRoundedRect(bar_x, margin_y, bar_w, h - margin_y * 2, 6, 6)

        # Fill
        ratio = self._value / MAX_ALTITUDE
        fill_h = int((h - margin_y * 2) * ratio)
        fill_y = h - margin_y - fill_h

        if self._value < WARN_THRESHOLD:
            top_c, bot_c = QColor("#fb7185"), QColor("#e11d48")
        elif self._value < 0.6:
            top_c, bot_c = QColor("#fbbf24"), QColor("#f59e0b")
        else:
            top_c, bot_c = QColor("#6ee7b7"), QColor("#059669")

        grad = QLinearGradient(bar_x, fill_y, bar_x, fill_y + fill_h)
        grad.setColorAt(0, top_c)
        grad.setColorAt(1, bot_c)
        p.setBrush(grad)
        p.drawRoundedRect(bar_x, fill_y, bar_w, fill_h, 6, 6)

        # Scale ticks
        tick_pen = QPen(QColor("#1a3a2e"))
        tick_pen.setWidth(1)
        p.setPen(tick_pen)
        font = QFont("JetBrains Mono", 7)
        p.setFont(font)
        p.setPen(QColor("#6b8f82"))
        for m in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
            y_ = int(h - margin_y - (m / MAX_ALTITUDE) * (h - margin_y * 2))
            p.drawLine(bar_x + bar_w, y_, bar_x + bar_w + 6, y_)
            p.drawText(bar_x + bar_w + 8, y_ + 4, f"{m:.1f}")

        # Warning threshold line
        warn_y = int(h - margin_y - (WARN_THRESHOLD / MAX_ALTITUDE) * (h - margin_y * 2))
        warn_pen = QPen(QColor("#fb7185"))
        warn_pen.setWidth(1)
        warn_pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(warn_pen)
        p.drawLine(bar_x - 4, warn_y, bar_x + bar_w + 4, warn_y)

        p.end()


class AltitudePanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panelCard")
        self._value = 0.0
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Header
        hdr = QHBoxLayout()
        t = QLabel("ALTITUDE")
        t.setObjectName("panelTitle")
        s = QLabel("(Height from pool floor)")
        s.setObjectName("panelSubTitle")
        hdr.addWidget(t)
        hdr.addWidget(s)
        hdr.addStretch()
        layout.addLayout(hdr)

        # Body: gauge + numeric display
        body = QHBoxLayout()

        self._gauge = AltitudeGauge()
        self._gauge.setFixedWidth(80)
        body.addWidget(self._gauge)

        # Right side: big number + labels
        right = QVBoxLayout()
        right.setSpacing(4)

        self._value_lbl = QLabel("0.00")
        self._value_lbl.setObjectName("bigDataLabel")
        self._value_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addStretch()
        right.addWidget(self._value_lbl)

        self._unit_lbl = QLabel("METERS")
        self._unit_lbl.setObjectName("unitLabel")
        self._unit_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addWidget(self._unit_lbl)

        self._depth_lbl = QLabel("Depth: -- m")
        self._depth_lbl.setObjectName("dataLabel")
        self._depth_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addWidget(self._depth_lbl)

        self._warn_lbl = QLabel("")
        self._warn_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._warn_lbl.setStyleSheet("color: #fb7185; font-size: 11px; font-weight: 700;")
        right.addWidget(self._warn_lbl)
        right.addStretch()
        body.addLayout(right, 1)

        layout.addLayout(body, 1)

        # Bottom progress bar
        self._bar = QProgressBar()
        self._bar.setRange(0, 300)
        self._bar.setValue(0)
        self._bar.setFixedHeight(10)
        self._bar.setTextVisible(False)
        self._bar.setToolTip("Altitude level")
        layout.addWidget(self._bar)

    # ── Public API ──────────────────────────────────────────────
    @pyqtSlot(dict)
    def update_telemetry(self, data: dict):
        alt = data.get("altitude", 0.0)
        depth = data.get("depth", 0.0)
        self._set_value(alt, depth)

    def _set_value(self, alt: float, depth: float = 0.0):
        self._value = alt
        self._gauge.set_value(alt)
        self._value_lbl.setText(f"{alt:.2f}")
        self._depth_lbl.setText(f"Depth: {depth:.2f} m")
        bar_val = int(alt / MAX_ALTITUDE * 300)
        self._bar.setValue(bar_val)

        if alt < WARN_THRESHOLD:
            self._warn_lbl.setText("⚠  TOO LOW!")
            self._bar.setObjectName("dangerBar")
        elif alt < 0.6:
            self._warn_lbl.setText("△  CAUTION")
            self._bar.setObjectName("warningBar")
        else:
            self._warn_lbl.setText("")
            self._bar.setObjectName("")
        self._bar.style().unpolish(self._bar)
        self._bar.style().polish(self._bar)
