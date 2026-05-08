"""
Telemetry Engine — ROV Dashboard
Simulates realtime sensor data with smooth random walk.
"""
import math
import time
import random
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal


class TelemetryThread(QThread):
    """Emits simulated telemetry every 100 ms."""
    telemetry_update = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False

        # State variables (smooth random walk)
        self._depth     = 0.0
        self._heading   = 0.0
        self._pitch     = 0.0
        self._roll      = 0.0
        self._yaw       = 0.0
        self._speed     = 0.0
        self._x         = 0.0
        self._y         = 0.0
        self._altitude  = 1.2

        self._t = 0.0
        self._mission_active = False

    # ── Public API ──────────────────────────────────────────────
    def start_telemetry(self):
        self._running = True
        self.start()

    def stop_telemetry(self):
        self._running = False
        self.wait(2000)

    def set_mission(self, active: bool):
        self._mission_active = active

    def reset_trajectory(self):
        self._x = 0.0
        self._y = 0.0

    # ── Thread run loop ─────────────────────────────────────────
    def run(self):
        while self._running:
            self._t += 0.1
            self._update()
            self.telemetry_update.emit(self._snapshot())
            self.msleep(100)

    def _update(self):
        t = self._t
        # Sinusoidal depth simulation
        self._depth    = 1.5 + 0.8 * math.sin(t * 0.3) + random.gauss(0, 0.02)
        self._depth    = max(0.0, min(5.0, self._depth))

        # Altitude (inversely related to depth)
        self._altitude = max(0.1, 2.0 - self._depth * 0.4 + random.gauss(0, 0.03))

        # Orientation
        self._heading  = (self._heading + random.gauss(0, 0.5)) % 360
        self._pitch    = 5 * math.sin(t * 0.7) + random.gauss(0, 0.3)
        self._roll     = 3 * math.cos(t * 0.5) + random.gauss(0, 0.2)
        self._yaw      = self._heading

        # Speed
        self._speed    = 0.3 + 0.2 * math.sin(t * 0.4) + random.gauss(0, 0.02)
        self._speed    = max(0.0, self._speed)

        # Trajectory (lissajous-like path)
        if self._mission_active:
            self._x += 0.02 * math.cos(t * 0.2)
            self._y += 0.02 * math.sin(t * 0.15)

    def _snapshot(self) -> dict:
        return {
            "depth":     round(self._depth, 3),
            "altitude":  round(self._altitude, 3),
            "heading":   round(self._heading, 1),
            "pitch":     round(self._pitch, 2),
            "roll":      round(self._roll, 2),
            "yaw":       round(self._yaw, 1),
            "speed":     round(self._speed, 3),
            "x":         round(self._x, 4),
            "y":         round(self._y, 4),
            "timestamp": time.time(),
        }
