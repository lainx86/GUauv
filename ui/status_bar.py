"""
Footer Status Bar — ROV Dashboard
Dynamic status indicators with color-coded states.
"""
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget, QSizePolicy


class StatusIndicator(QLabel):
    """A single status badge that can switch between ok/warn/err states."""

    _STYLES = {
        "ok":   "statusOk",
        "warn": "statusWarn",
        "err":  "statusErr",
    }

    def __init__(self, text: str, state: str = "ok", parent=None):
        super().__init__(text, parent)
        self._text = text
        self.set_state(state)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def set_state(self, state: str, text: str | None = None):
        if text:
            self._text = text
        self.setObjectName(self._STYLES.get(state, "statusOk"))
        self.setText(self._text)
        # Force style refresh
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()


class FooterStatusBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statusBar")
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(12)

        # Left: status indicators
        self.mode_ind   = StatusIndicator("AUTO MODE",   "ok")
        self.conn_ind   = StatusIndicator("CONNECTED",   "ok")
        self.sensor_ind = StatusIndicator("SENSOR OK",   "ok")
        self.log_ind    = StatusIndicator("● REC",       "err")

        for ind in [self.mode_ind, self.conn_ind, self.sensor_ind, self.log_ind]:
            layout.addWidget(ind)

        layout.addStretch()

        # Right: keyboard shortcuts hint
        hint = QLabel("F11 Fullscreen  |  Space Mission  |  R Reset  |  S Snapshot")
        hint.setStyleSheet("""
            font-family: 'JetBrains Mono', monospace;
            font-size: 9px;
            color: #1a3a2e;
            letter-spacing: 1px;
        """)
        layout.addWidget(hint)

        # FPS label
        self._fps_lbl = QLabel("FPS: --")
        self._fps_lbl.setStyleSheet("""
            font-family: 'JetBrains Mono', monospace;
            font-size: 10px;
            color: #6b8f82;
            padding-left: 12px;
        """)
        layout.addWidget(self._fps_lbl)

        # Blink timer for REC indicator
        self._blink = True
        self._blink_timer = QTimer(self)
        self._blink_timer.timeout.connect(self._blink_rec)
        self._blink_timer.start(600)

    # ── Public API ──────────────────────────────────────────────
    def set_mode(self, text: str, state: str = "ok"):
        self.mode_ind.set_state(state, text)

    def set_connection(self, connected: bool):
        if connected:
            self.conn_ind.set_state("ok", "CONNECTED")
        else:
            self.conn_ind.set_state("err", "DISCONNECTED")

    def set_sensor(self, ok: bool):
        if ok:
            self.sensor_ind.set_state("ok", "SENSOR OK")
        else:
            self.sensor_ind.set_state("warn", "SENSOR WARN")

    def set_recording(self, recording: bool):
        self._recording = recording
        if not recording:
            self.log_ind.set_state("ok", "LOGGING")
            self._blink_timer.stop()
        else:
            self._blink_timer.start(600)

    def set_fps(self, fps: float):
        self._fps_lbl.setText(f"FPS: {fps:.1f}")

    # ── Internal ─────────────────────────────────────────────────
    def _blink_rec(self):
        self._blink = not self._blink
        if self._blink:
            self.log_ind.set_state("err", "● REC")
        else:
            self.log_ind.set_state("ok", "○ REC")
