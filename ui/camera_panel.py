"""
Camera Panel — ROV Dashboard
Displays live webcam stream with FPS, connection indicator,
snapshot button, and animated offline placeholder.

qr_mode=True  → Webcam 1: shows "QR SCANNING" badge overlay
qr_mode=False → Webcam 2: shows "BOTTOM CAM" badge
"""
import os
import time
from PyQt6.QtCore import Qt, QTimer, QRect, pyqtSlot
from PyQt6.QtGui import QImage, QPixmap, QPainter, QColor, QPen, QFont
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy, QWidget
)
from core.camera_manager import CameraThread


class AnimatedPlaceholder(QLabel):
    """Emerald scan-line animation when camera is offline."""

    def __init__(self, label_text: str = "WEBCAM OFFLINE", parent=None):
        super().__init__(parent)
        self._label_text = label_text
        self._scan_y = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)
        self.setMinimumSize(320, 180)

    def _tick(self):
        self._scan_y = (self._scan_y + 3) % max(1, self.height())
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#080f0d"))

        # Grid
        pen = QPen(QColor("#0d1a16"))
        pen.setWidth(1)
        p.setPen(pen)
        for x in range(0, self.width(), 30):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 30):
            p.drawLine(0, y, self.width(), y)

        # Scan line glow
        for i in range(8):
            y_ = self._scan_y - i
            if 0 <= y_ < self.height():
                alpha = max(0, 55 - i * 7)
                sp = QPen(QColor(52, 211, 153, alpha))
                sp.setWidth(2 if i == 0 else 1)
                p.setPen(sp)
                p.drawLine(0, y_, self.width(), y_)

        # Status text
        p.setPen(QColor("#1a3a2e"))
        p.setFont(QFont("JetBrains Mono", 10, QFont.Weight.Bold))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"◈  {self._label_text}  ◈")

        # Corner brackets
        bp = QPen(QColor("#34d399"))
        bp.setWidth(2)
        p.setPen(bp)
        sz, m = 16, 10
        p.drawLine(m, m, m + sz, m);     p.drawLine(m, m, m, m + sz)
        p.drawLine(self.width()-m, m, self.width()-m-sz, m);   p.drawLine(self.width()-m, m, self.width()-m, m+sz)
        p.drawLine(m, self.height()-m, m+sz, self.height()-m); p.drawLine(m, self.height()-m, m, self.height()-m-sz)
        p.drawLine(self.width()-m, self.height()-m, self.width()-m-sz, self.height()-m)
        p.drawLine(self.width()-m, self.height()-m, self.width()-m, self.height()-m-sz)
        p.end()


class CameraPanel(QFrame):
    """Single webcam display panel."""

    def __init__(
        self,
        title: str = "WEBCAM 1",
        subtitle: str = "(QR Scanner)",
        camera_index: int = 0,
        show_source_selector: bool = False,   # kept for compatibility, ignored
        qr_mode: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("panelCard")
        self._camera_index = camera_index
        self._qr_mode = qr_mode
        self._snapshot_count = 0
        self._fps_value = 0.0

        self._build_ui(title, subtitle)
        self._build_camera_thread()

    # ── UI Construction ──────────────────────────────────────────
    def _build_ui(self, title: str, subtitle: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # ── Header row ───────────────────────────────────────────
        header = QHBoxLayout()

        t_lbl = QLabel(title)
        t_lbl.setObjectName("panelTitle")
        s_lbl = QLabel(subtitle)
        s_lbl.setObjectName("panelSubTitle")
        header.addWidget(t_lbl)
        header.addWidget(s_lbl)
        header.addStretch()

        # QR mode badge
        if self._qr_mode:
            qr_badge = QLabel("◈ QR SCAN")
            qr_badge.setStyleSheet("""
                font-family: 'JetBrains Mono', monospace;
                font-size: 9px;
                font-weight: 700;
                color: #080f0d;
                background-color: #34d399;
                border-radius: 4px;
                padding: 2px 6px;
                letter-spacing: 1px;
            """)
            header.addWidget(qr_badge)
        else:
            pool_badge = QLabel("◎ POOL CAM")
            pool_badge.setStyleSheet("""
                font-family: 'JetBrains Mono', monospace;
                font-size: 9px;
                font-weight: 700;
                color: #080f0d;
                background-color: #6b8f82;
                border-radius: 4px;
                padding: 2px 6px;
                letter-spacing: 1px;
            """)
            header.addWidget(pool_badge)

        # Connection dot + FPS
        self._conn_dot = QLabel("●")
        self._conn_dot.setStyleSheet("color: #fb7185; font-size: 10px; padding-left:4px;")
        self._fps_lbl = QLabel("-- FPS")
        self._fps_lbl.setObjectName("dataLabel")
        header.addWidget(self._conn_dot)
        header.addWidget(self._fps_lbl)
        layout.addLayout(header)

        # ── Video area ───────────────────────────────────────────
        self._video_container = QWidget()
        self._video_container.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        vc_layout = QVBoxLayout(self._video_container)
        vc_layout.setContentsMargins(0, 0, 0, 0)

        placeholder_text = "QR SCANNER OFFLINE" if self._qr_mode else "POOL CAM OFFLINE"
        self._placeholder = AnimatedPlaceholder(placeholder_text)
        vc_layout.addWidget(self._placeholder)

        self._video_lbl = QLabel()
        self._video_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._video_lbl.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._video_lbl.hide()
        vc_layout.addWidget(self._video_lbl)

        layout.addWidget(self._video_container, 1)

        # ── Footer ───────────────────────────────────────────────
        footer = QHBoxLayout()

        # Webcam index label
        idx_lbl = QLabel(f"Webcam #{self._camera_index}")
        idx_lbl.setStyleSheet("font-family: 'JetBrains Mono'; font-size: 9px; color: #1a3a2e;")
        footer.addWidget(idx_lbl)
        footer.addStretch()

        if self._qr_mode:
            # QR mode: show current scan status in footer
            self._scan_status = QLabel("Scanning...")
            self._scan_status.setStyleSheet(
                "font-family: 'JetBrains Mono'; font-size: 9px; color: #6b8f82;"
            )
            footer.addWidget(self._scan_status)

        snap_btn = QPushButton("📷 Snapshot")
        snap_btn.setToolTip("Save current frame (shortcut: S)")
        snap_btn.clicked.connect(self._take_snapshot)
        footer.addWidget(snap_btn)

        layout.addLayout(footer)

    # ── Camera Thread ────────────────────────────────────────────
    def _build_camera_thread(self):
        self._thread = CameraThread(self._camera_index)
        self._thread.frame_ready.connect(self._on_frame)
        self._thread.fps_update.connect(self._on_fps)
        self._thread.status_changed.connect(self._on_status)
        self._thread.start_capture()

    # ── Slots ────────────────────────────────────────────────────
    @pyqtSlot(QImage)
    def _on_frame(self, img: QImage):
        pm = QPixmap.fromImage(img)
        scaled = pm.scaled(
            self._video_lbl.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._video_lbl.setPixmap(scaled)

    @pyqtSlot(float)
    def _on_fps(self, fps: float):
        self._fps_value = fps
        self._fps_lbl.setText(f"{fps:.1f} FPS")

    @pyqtSlot(bool)
    def _on_status(self, connected: bool):
        if connected:
            self._conn_dot.setStyleSheet("color: #34d399; font-size: 10px; padding-left:4px;")
            self._placeholder.hide()
            self._video_lbl.show()
        else:
            self._conn_dot.setStyleSheet("color: #fb7185; font-size: 10px; padding-left:4px;")
            self._video_lbl.hide()
            self._placeholder.show()

    def update_qr_status(self, side: str, valid: bool):
        """Called by QR panel to update footer scan status on Camera 1."""
        if self._qr_mode and hasattr(self, "_scan_status"):
            if valid:
                self._scan_status.setText(f"✓ SIDE {side} detected")
                self._scan_status.setStyleSheet(
                    "font-family: 'JetBrains Mono'; font-size: 9px; color: #34d399; font-weight:700;"
                )
            else:
                self._scan_status.setText(f"✗ Invalid QR")
                self._scan_status.setStyleSheet(
                    "font-family: 'JetBrains Mono'; font-size: 9px; color: #fb7185;"
                )

    def _take_snapshot(self):
        os.makedirs("snapshots", exist_ok=True)
        self._snapshot_count += 1
        ts = time.strftime("%Y%m%d_%H%M%S")
        cam_name = "qrscan" if self._qr_mode else "pool"
        filepath = f"snapshots/{cam_name}_{ts}_{self._snapshot_count}.jpg"
        self._thread.snapshot(filepath)

    # ── Cleanup ──────────────────────────────────────────────────
    def closeEvent(self, event):
        self._thread.stop_capture()
        super().closeEvent(event)
