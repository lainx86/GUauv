"""
QR Code Panel — ROV Dashboard
Realtime QR detection with scan-line animation, history, and status badges.
This panel receives frames from an existing CameraThread (shared feed).
"""
import time
import numpy as np
from PyQt6.QtCore import Qt, QTimer, pyqtSlot, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QPainter, QColor, QPen
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QProgressBar, QWidget, QSizePolicy
)
from core.qr_detector import QRDetector, QRResult


class ScanOverlay(QLabel):
    """Animated scan-line overlay for QR view."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._y = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(20)

    def _tick(self):
        self._y = (self._y + 4) % max(1, self.height())
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        pen = QPen(QColor(52, 211, 153, 80))
        pen.setWidth(2)
        p.setPen(pen)
        p.drawLine(0, self._y, self.width(), self._y)
        for i in range(1, 10):
            alpha = max(0, 50 - i * 5)
            gp = QPen(QColor(52, 211, 153, alpha))
            gp.setWidth(1)
            p.setPen(gp)
            y_ = self._y - i
            if 0 <= y_ < self.height():
                p.drawLine(0, y_, self.width(), y_)
        p.end()


class QRPanel(QFrame):
    """
    QR panel that receives QImage frames via feed_frame().
    Attach it to Webcam 1's CameraThread.frame_ready signal from the dashboard.
    Emits qr_status_changed(side, valid) when QR is detected.
    """
    qr_status_changed = pyqtSignal(str, bool)  # (side, valid)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panelCard")
        self._history: list[QRResult] = []
        self._max_history = 5
        self._frame_skip = 0   # process QR every N frames to save CPU

        self._detector = QRDetector(self)
        self._detector.qr_detected.connect(self._on_qr)

        self._build_ui()

    # ── UI ────────────────────────────────────────────────────────
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # Header
        hdr = QHBoxLayout()
        t = QLabel("QR CODE")
        t.setObjectName("panelTitle")
        s = QLabel("& STATUS")
        s.setObjectName("panelSubTitle")
        hdr.addWidget(t)
        hdr.addWidget(s)
        hdr.addStretch()
        self._conn_dot = QLabel("●")
        self._conn_dot.setStyleSheet("color: #6b8f82; font-size: 10px;")
        hdr.addWidget(self._conn_dot)
        layout.addLayout(hdr)

        # Video area
        video_frame = QWidget()
        video_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        video_frame.setMinimumHeight(120)
        vf_layout = QVBoxLayout(video_frame)
        vf_layout.setContentsMargins(0, 0, 0, 0)

        self._video_lbl = QLabel()
        self._video_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._video_lbl.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._video_lbl.setStyleSheet("background: #080f0d; border-radius: 6px;")
        # Placeholder text
        self._video_lbl.setText("Shared feed from Camera 1")
        self._video_lbl.setStyleSheet(
            "color: #1a3a2e; font-size: 10px; background: #080f0d; border-radius:6px;"
        )
        vf_layout.addWidget(self._video_lbl)

        self._overlay = ScanOverlay(self._video_lbl)
        self._overlay.setGeometry(self._video_lbl.rect())
        layout.addWidget(video_frame, 1)

        # Status row
        status_row = QHBoxLayout()

        self._side_lbl = QLabel("SIDE: —")
        self._side_lbl.setObjectName("bigDataLabel")
        status_row.addWidget(self._side_lbl)
        status_row.addStretch()

        self._valid_badge = QLabel("WAITING")
        self._valid_badge.setObjectName("statusWarn")
        self._valid_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._valid_badge.setFixedHeight(26)
        self._valid_badge.setFixedWidth(90)
        status_row.addWidget(self._valid_badge)
        layout.addLayout(status_row)

        # Timestamp
        self._ts_lbl = QLabel("Last scan: —")
        self._ts_lbl.setObjectName("dataLabel")
        layout.addWidget(self._ts_lbl)

        # Confidence bar
        conf_row = QHBoxLayout()
        conf_lbl = QLabel("Confidence")
        conf_lbl.setObjectName("dataLabel")
        conf_lbl.setFixedWidth(78)
        self._conf_bar = QProgressBar()
        self._conf_bar.setRange(0, 100)
        self._conf_bar.setValue(0)
        self._conf_bar.setFixedHeight(8)
        self._conf_bar.setTextVisible(False)
        conf_row.addWidget(conf_lbl)
        conf_row.addWidget(self._conf_bar)
        layout.addLayout(conf_row)

        # History
        hist_lbl = QLabel("HISTORY")
        hist_lbl.setObjectName("panelSubTitle")
        layout.addWidget(hist_lbl)

        self._hist_list = QListWidget()
        self._hist_list.setMaximumHeight(80)
        layout.addWidget(self._hist_list)

    # ── Public: receive frames from shared camera thread ──────────
    @pyqtSlot(QImage)
    def feed_frame(self, img: QImage):
        """Call this with Camera 1's frames to run QR detection."""
        self._frame_skip += 1
        # Show every 3rd frame in the QR panel view; run detection every 6th
        if self._frame_skip % 3 == 0:
            self._show_frame(img)
        if self._frame_skip % 6 == 0:
            self._run_detection(img)
        if self._frame_skip > 600:
            self._frame_skip = 0

        self._conn_dot.setStyleSheet("color: #34d399; font-size: 10px;")

    def _show_frame(self, img: QImage):
        pm = QPixmap.fromImage(img)
        scaled = pm.scaled(
            self._video_lbl.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._video_lbl.setPixmap(scaled)
        self._overlay.setGeometry(self._video_lbl.rect())

    def _run_detection(self, img: QImage):
        import cv2
        img_rgb = img.convertToFormat(QImage.Format.Format_RGB888)
        w, h = img_rgb.width(), img_rgb.height()
        ptr = img_rgb.bits()
        ptr.setsize(h * w * 3)
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((h, w, 3))
        bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        self._detector.process_frame(bgr)

    # ── QR Slots ──────────────────────────────────────────────────
    @pyqtSlot(object)
    def _on_qr(self, result: QRResult):
        self._side_lbl.setText(f"SIDE: {result.side}")

        if result.valid:
            self._valid_badge.setText("✓ VALID")
            self._valid_badge.setObjectName("statusOk")
        else:
            self._valid_badge.setText("✗ INVALID")
            self._valid_badge.setObjectName("statusErr")
        self._valid_badge.style().unpolish(self._valid_badge)
        self._valid_badge.style().polish(self._valid_badge)

        self._ts_lbl.setText(f"Last scan: {result.timestamp_str()}  |  \"{result.raw[:22]}\"")
        self._conf_bar.setValue(int(result.confidence * 100))

        self._history.insert(0, result)
        if len(self._history) > self._max_history:
            self._history.pop()
        self._refresh_history()

    def _refresh_history(self):
        self._hist_list.clear()
        for r in self._history:
            icon = "✓" if r.valid else "✗"
            text = f"{icon} [{r.timestamp_str()}] SIDE {r.side}  —  {r.raw[:20]}"
            item = QListWidgetItem(text)
            item.setForeground(
                QColor("#34d399") if r.valid else QColor("#fb7185")
            )
            self._hist_list.addItem(item)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._overlay.setGeometry(self._video_lbl.rect())
