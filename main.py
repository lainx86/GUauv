"""
ROV Monitoring & Control System
Entry point — Futuristic boot splash + Dashboard launch.

Controls:
  F11      Toggle fullscreen
  Space    Start / Stop mission
  R        Reset trajectory
  S        Snapshot cameras
  Escape   Exit fullscreen
"""

import sys
import math
import time
from pathlib import Path

from PyQt6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
    QThread, pyqtSignal
)
from PyQt6.QtGui import (
    QPainter, QColor, QFont, QLinearGradient, QPen,
    QFontDatabase, QIcon
)
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel,
    QProgressBar, QGraphicsOpacityEffect, QSplashScreen
)

# ── Config ────────────────────────────────────────────────────────
TEAM_NAME  = "TEAM ROV"
UNIVERSITY = "Universitas Diponegoro"


# ── Stylesheet loader ─────────────────────────────────────────────
def load_stylesheet() -> str:
    qss_path = Path(__file__).parent / "styles" / "emerald_theme.qss"
    if qss_path.exists():
        return qss_path.read_text(encoding="utf-8")
    return ""


# ── Splash Screen ─────────────────────────────────────────────────
class SplashScreen(QWidget):
    """Futuristic boot splash with animated progress bar."""

    launch_ready = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(640, 380)

        # Center on screen
        screen = QApplication.primaryScreen().geometry()
        self.move(
            (screen.width()  - self.width())  // 2,
            (screen.height() - self.height()) // 2,
        )

        self._progress = 0
        self._scan_y = 0
        self._dots = 0
        self._build_ui()

        # Progress animation timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)

        # Scan line timer
        self._scan_timer = QTimer(self)
        self._scan_timer.timeout.connect(self._scan_tick)
        self._scan_timer.start(15)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignmentFlag.AlignBottom)

        # Bottom info area
        bottom = QWidget()
        bottom.setFixedHeight(90)
        bottom.setStyleSheet("background: transparent;")
        b_layout = QVBoxLayout(bottom)
        b_layout.setContentsMargins(40, 0, 40, 20)
        b_layout.setSpacing(8)

        self._status_lbl = QLabel("INITIALIZING SYSTEMS...")
        self._status_lbl.setStyleSheet("""
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            color: #34d399;
            letter-spacing: 2px;
        """)

        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setFixedHeight(6)
        self._bar.setTextVisible(False)
        self._bar.setStyleSheet("""
            QProgressBar {
                background-color: #122a22;
                border: none;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #059669, stop:0.5 #34d399, stop:1 #6ee7b7
                );
                border-radius: 3px;
            }
        """)

        b_layout.addWidget(self._status_lbl)
        b_layout.addWidget(self._bar)
        layout.addStretch()
        layout.addWidget(bottom)

    def _tick(self):
        self._progress += 1.2
        if self._progress >= 100:
            self._progress = 100
            self._timer.stop()
            self._bar.setValue(100)
            self._status_lbl.setText("SYSTEM READY — LAUNCHING...")
            QTimer.singleShot(600, self.launch_ready.emit)
        else:
            self._bar.setValue(int(self._progress))
            steps = [
                (10,  "LOADING CORE MODULES..."),
                (25,  "INITIALIZING CAMERA SUBSYSTEM..."),
                (40,  "STARTING QR DETECTION ENGINE..."),
                (55,  "CALIBRATING SENSORS..."),
                (70,  "CONNECTING TELEMETRY..."),
                (85,  "BUILDING TRAJECTORY MAP..."),
                (95,  "FINALIZING UI COMPONENTS..."),
            ]
            for thresh, msg in reversed(steps):
                if self._progress >= thresh:
                    self._status_lbl.setText(msg)
                    break

    def _scan_tick(self):
        self._scan_y = (self._scan_y + 3) % self.height()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        p.setBrush(QColor("#080f0d"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(self.rect(), 16, 16)

        # Border glow
        border_pen = QPen(QColor("#1a3a2e"))
        border_pen.setWidth(2)
        p.setPen(border_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(1, 1, self.width() - 2, self.height() - 2, 15, 15)

        # Inner emerald glow
        inner_pen = QPen(QColor(52, 211, 153, 40))
        inner_pen.setWidth(1)
        p.setPen(inner_pen)
        p.drawRoundedRect(4, 4, self.width() - 8, self.height() - 8, 13, 13)

        # Grid lines
        grid_pen = QPen(QColor(26, 58, 46, 60))
        grid_pen.setWidth(1)
        p.setPen(grid_pen)
        for x in range(0, self.width(), 32):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 32):
            p.drawLine(0, y, self.width(), y)

        # Scan line
        scan_pen = QPen(QColor(52, 211, 153, 50))
        scan_pen.setWidth(2)
        p.setPen(scan_pen)
        p.drawLine(0, self._scan_y, self.width(), self._scan_y)
        for i in range(1, 12):
            a = max(0, 40 - i * 3)
            gp = QPen(QColor(52, 211, 153, a))
            gp.setWidth(1)
            p.setPen(gp)
            y_ = self._scan_y - i
            if 0 <= y_ < self.height():
                p.drawLine(0, y_, self.width(), y_)

        # Hexagon decoration (top-left)
        self._draw_hex(p, 60, 80, 40)

        # Main title
        p.setPen(QColor("#34d399"))
        title_font = QFont("Inter", 28, QFont.Weight.Bold)
        p.setFont(title_font)
        p.drawText(0, 60, self.width(), 60, Qt.AlignmentFlag.AlignCenter, "ROV MONITORING")

        p.setPen(QColor("#6ee7b7"))
        sub_font = QFont("Inter", 13)
        p.setFont(sub_font)
        p.drawText(0, 110, self.width(), 30, Qt.AlignmentFlag.AlignCenter, "MISSION CONTROL SYSTEM")

        # Team info
        p.setPen(QColor("#6b8f82"))
        info_font = QFont("JetBrains Mono", 9)
        p.setFont(info_font)
        p.drawText(0, 150, self.width(), 20, Qt.AlignmentFlag.AlignCenter,
                   f"{TEAM_NAME}  ◈  {UNIVERSITY}")

        # Corner brackets
        brac_pen = QPen(QColor("#34d399"))
        brac_pen.setWidth(2)
        p.setPen(brac_pen)
        sz, m = 20, 10
        # TL
        p.drawLine(m, m, m + sz, m)
        p.drawLine(m, m, m, m + sz)
        # TR
        p.drawLine(self.width() - m, m, self.width() - m - sz, m)
        p.drawLine(self.width() - m, m, self.width() - m, m + sz)
        # BL
        p.drawLine(m, self.height() - m, m + sz, self.height() - m)
        p.drawLine(m, self.height() - m, m, self.height() - m - sz)
        # BR
        p.drawLine(self.width() - m, self.height() - m, self.width() - m - sz, self.height() - m)
        p.drawLine(self.width() - m, self.height() - m, self.width() - m, self.height() - m - sz)

        p.end()

    def _draw_hex(self, p: QPainter, cx: float, cy: float, r: float):
        """Draw a decorative hexagon."""
        from PyQt6.QtGui import QPolygonF
        from PyQt6.QtCore import QPointF
        pts = QPolygonF()
        for i in range(6):
            angle = math.radians(60 * i - 30)
            pts.append(QPointF(cx + r * math.cos(angle), cy + r * math.sin(angle)))
        pen = QPen(QColor(52, 211, 153, 30))
        pen.setWidth(1)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolygon(pts)
        # Inner hex
        pts2 = QPolygonF()
        for i in range(6):
            angle = math.radians(60 * i - 30)
            pts2.append(QPointF(cx + (r * 0.6) * math.cos(angle), cy + (r * 0.6) * math.sin(angle)))
        pen2 = QPen(QColor(52, 211, 153, 15))
        pen2.setWidth(1)
        p.setPen(pen2)
        p.drawPolygon(pts2)


# ── Application entry point ────────────────────────────────────────
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ROV Monitoring System")
    app.setOrganizationName(UNIVERSITY)

    # Load stylesheet
    stylesheet = load_stylesheet()
    if stylesheet:
        app.setStyleSheet(stylesheet)

    # Show splash
    splash = SplashScreen()
    splash.show()
    app.processEvents()

    # Defer dashboard creation until splash finishes
    _dashboard = None

    def _launch():
        nonlocal _dashboard
        from ui.dashboard import Dashboard
        _dashboard = Dashboard(team_name=TEAM_NAME, university=UNIVERSITY)

        # Fade out splash
        effect = QGraphicsOpacityEffect(splash)
        splash.setGraphicsEffect(effect)
        splash._fade_anim = QPropertyAnimation(effect, b"opacity")
        splash._fade_anim.setDuration(400)
        splash._fade_anim.setStartValue(1.0)
        splash._fade_anim.setEndValue(0.0)
        splash._fade_anim.finished.connect(splash.close)
        splash._fade_anim.finished.connect(splash.deleteLater)
        splash._fade_anim.start()

        _dashboard.show()

    splash.launch_ready.connect(_launch)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
