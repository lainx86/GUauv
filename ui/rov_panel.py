"""
ROV Design Panel — ROV Dashboard
2D top-down ROV visualization with Pitch/Yaw/Roll indicators.
"""
import math
from PyQt6.QtCore import Qt, pyqtSlot, QPointF, QRectF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QLinearGradient,
    QPolygonF, QTransform
)
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QWidget, QSizePolicy, QGridLayout
)


class ROVCanvas(QWidget):
    """Custom widget that draws a top-down ROV schematic."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._yaw   = 0.0   # degrees
        self._pitch = 0.0
        self._roll  = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(160, 160)

    def set_orientation(self, yaw: float, pitch: float, roll: float):
        self._yaw   = yaw
        self._pitch = pitch
        self._roll  = roll
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = self.width() / 2
        cy = self.height() / 2
        scale = min(self.width(), self.height()) / 220

        p.translate(cx, cy)
        p.rotate(self._yaw)
        p.scale(scale, scale)

        # ── ROV Body ──────────────────────────────────────────────
        body_color = QColor("#0d1a16")
        border_pen = QPen(QColor("#34d399"))
        border_pen.setWidth(2)

        p.setPen(border_pen)
        p.setBrush(QBrush(body_color))
        p.drawRoundedRect(-55, -35, 110, 70, 12, 12)

        # Center glass dome
        grad = QLinearGradient(-20, -20, 20, 20)
        grad.setColorAt(0, QColor("#1a3a2e"))
        grad.setColorAt(1, QColor("#122a22"))
        p.setBrush(grad)
        p.drawEllipse(-18, -18, 36, 36)

        # Inner dome ring
        ring_pen = QPen(QColor("#34d399"))
        ring_pen.setWidth(1)
        p.setPen(ring_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(-12, -12, 24, 24)

        # ── Thrusters (4 corners) ─────────────────────────────────
        thruster_positions = [(-55, -38), (45, -38), (-55, 28), (45, 28)]
        thruster_pen = QPen(QColor("#34d399"))
        thruster_pen.setWidth(2)
        p.setPen(thruster_pen)
        p.setBrush(QBrush(QColor("#122a22")))
        for tx, ty in thruster_positions:
            p.drawEllipse(tx, ty, 10, 10)

        # ── Camera front ─────────────────────────────────────────
        cam_pen = QPen(QColor("#fbbf24"))
        cam_pen.setWidth(2)
        p.setPen(cam_pen)
        p.setBrush(QBrush(QColor("#2a2010")))
        p.drawRoundedRect(-10, -42, 20, 8, 3, 3)
        # FOV lines
        fov_pen = QPen(QColor(251, 191, 36, 60))
        fov_pen.setWidth(1)
        p.setPen(fov_pen)
        p.drawLine(0, -42, -20, -60)
        p.drawLine(0, -42,  20, -60)
        p.drawLine(-20, -60, 20, -60)

        # ── Axis arrows ───────────────────────────────────────────
        # X axis (red, forward)
        x_pen = QPen(QColor("#fb7185"))
        x_pen.setWidth(2)
        p.setPen(x_pen)
        p.drawLine(0, 0, 0, -55)
        self._arrow_head(p, QColor("#fb7185"), 0, -55, 0, -45)
        # Y axis (green, right)
        y_pen = QPen(QColor("#34d399"))
        y_pen.setWidth(2)
        p.setPen(y_pen)
        p.drawLine(0, 0, 55, 0)
        self._arrow_head(p, QColor("#34d399"), 55, 0, 45, 0)

        # Axis labels
        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
        p.setPen(QColor("#fb7185"))
        p.drawText(-8, -58, "X")
        p.setPen(QColor("#34d399"))
        p.drawText(58, 4, "Y")

        # Pitch/Roll tilt indicator (side view sketch in corner)
        self._draw_tilt_indicator(p, 60, 40, self._pitch, self._roll)

        p.end()

    def _arrow_head(self, p: QPainter, color: QColor, x: float, y: float, bx: float, by: float):
        dx, dy = x - bx, y - by
        length = math.hypot(dx, dy)
        if length < 1:
            return
        nx, ny = dx / length, dy / length
        px, py = -ny, nx
        size = 8
        pts = QPolygonF([
            QPointF(x, y),
            QPointF(bx + px * size / 2, by + py * size / 2),
            QPointF(bx - px * size / 2, by - py * size / 2),
        ])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(color))
        p.drawPolygon(pts)

    def _draw_tilt_indicator(self, p: QPainter, x: float, y: float, pitch: float, roll: float):
        """Mini pitch/roll horizon indicator."""
        p.save()
        p.translate(x, y)
        r = 18
        # Circle background
        p.setBrush(QBrush(QColor("#122a22")))
        p.setPen(QPen(QColor("#1a3a2e"), 1))
        p.drawEllipse(-r, -r, r * 2, r * 2)

        # Horizon line rotated by roll
        p.rotate(roll)
        horizon_pen = QPen(QColor("#34d399"), 1)
        p.setPen(horizon_pen)
        pitch_offset = int(pitch * 0.4)
        p.drawLine(-r + 2, pitch_offset, r - 2, pitch_offset)

        # Center cross
        p.rotate(-roll)
        p.setPen(QPen(QColor("#fbbf24"), 1))
        p.drawLine(-5, 0, 5, 0)
        p.drawLine(0, -5, 0, 5)

        p.restore()


class ROVPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panelCard")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Header
        hdr = QHBoxLayout()
        t = QLabel("ROV DESIGN")
        t.setObjectName("panelTitle")
        s = QLabel("(Orientation View)")
        s.setObjectName("panelSubTitle")
        hdr.addWidget(t)
        hdr.addWidget(s)
        hdr.addStretch()
        layout.addLayout(hdr)

        # Canvas
        self._canvas = ROVCanvas()
        layout.addWidget(self._canvas, 1)

        # IMU Data grid
        grid = QGridLayout()
        grid.setSpacing(6)

        def _data_pair(label: str) -> tuple[QLabel, QLabel]:
            lbl = QLabel(label)
            lbl.setObjectName("panelSubTitle")
            val = QLabel("--.-°")
            val.setObjectName("dataLabel")
            return lbl, val

        p_lbl, self._pitch_val = _data_pair("PITCH")
        r_lbl, self._roll_val  = _data_pair("ROLL")
        y_lbl, self._yaw_val   = _data_pair("YAW")
        h_lbl, self._head_val  = _data_pair("HEADING")
        d_lbl, self._depth_val = _data_pair("DEPTH")
        s_lbl, self._spd_val   = _data_pair("SPEED")

        pairs = [
            (p_lbl, self._pitch_val, r_lbl, self._roll_val),
            (y_lbl, self._yaw_val,   h_lbl, self._head_val),
            (d_lbl, self._depth_val, s_lbl, self._spd_val),
        ]
        for row_i, (l1, v1, l2, v2) in enumerate(pairs):
            grid.addWidget(l1, row_i, 0)
            grid.addWidget(v1, row_i, 1)
            grid.addWidget(l2, row_i, 2)
            grid.addWidget(v2, row_i, 3)

        layout.addLayout(grid)

    # ── Public API ──────────────────────────────────────────────
    @pyqtSlot(dict)
    def update_telemetry(self, data: dict):
        pitch   = data.get("pitch", 0.0)
        roll    = data.get("roll", 0.0)
        yaw     = data.get("yaw", 0.0)
        heading = data.get("heading", 0.0)
        depth   = data.get("depth", 0.0)
        speed   = data.get("speed", 0.0)

        self._canvas.set_orientation(yaw, pitch, roll)
        self._pitch_val.setText(f"{pitch:+.1f}°")
        self._roll_val.setText(f"{roll:+.1f}°")
        self._yaw_val.setText(f"{yaw:.1f}°")
        self._head_val.setText(f"{heading:.1f}°")
        self._depth_val.setText(f"{depth:.2f} m")
        self._spd_val.setText(f"{speed:.3f} m/s")
