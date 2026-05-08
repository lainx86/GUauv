"""
Core Camera Manager — ROV Dashboard
Handles multi-webcam capture in a dedicated QThread.
"""
import cv2
import time
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker
from PyQt6.QtGui import QImage


class CameraThread(QThread):
    """Capture loop for a single camera index."""
    frame_ready = pyqtSignal(QImage)
    fps_update = pyqtSignal(float)
    status_changed = pyqtSignal(bool)   # True = connected

    def __init__(self, camera_index: int = 0, parent=None):
        super().__init__(parent)
        self.camera_index = camera_index
        self._running = False
        self._mutex = QMutex()
        self._cap = None
        self._recording = False
        self._writer = None
        self.reconnect_interval = 2.0   # seconds

    # ── Public API ──────────────────────────────────────────────
    def start_capture(self):
        self._running = True
        self.start()

    def stop_capture(self):
        with QMutexLocker(self._mutex):
            self._running = False
        self.wait(3000)

    def set_camera(self, index: int):
        with QMutexLocker(self._mutex):
            self.camera_index = index
            if self._cap and self._cap.isOpened():
                self._cap.release()
                self._cap = None

    def start_recording(self, filepath: str, fps: float = 20.0):
        if self._cap and self._cap.isOpened():
            w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            self._writer = cv2.VideoWriter(filepath, fourcc, fps, (w, h))
            self._recording = True

    def stop_recording(self):
        self._recording = False
        if self._writer:
            self._writer.release()
            self._writer = None

    def snapshot(self, filepath: str):
        """Save the latest frame to disk."""
        if self._cap and self._cap.isOpened():
            ret, frame = self._cap.read()
            if ret:
                cv2.imwrite(filepath, frame)

    # ── Thread run loop ─────────────────────────────────────────
    def run(self):
        frame_count = 0
        t_start = time.time()

        while True:
            with QMutexLocker(self._mutex):
                if not self._running:
                    break
                idx = self.camera_index

            # Open camera if needed
            if self._cap is None or not self._cap.isOpened():
                self._cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
                self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                if not self._cap.isOpened():
                    self.status_changed.emit(False)
                    self.msleep(int(self.reconnect_interval * 1000))
                    continue
                self.status_changed.emit(True)

            ret, frame = self._cap.read()
            if not ret:
                self.status_changed.emit(False)
                self._cap.release()
                self._cap = None
                self.msleep(int(self.reconnect_interval * 1000))
                continue

            # Record if active
            if self._recording and self._writer:
                self._writer.write(frame)

            # Convert to QImage
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            img = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
            self.frame_ready.emit(img.copy())

            # FPS calculation
            frame_count += 1
            elapsed = time.time() - t_start
            if elapsed >= 1.0:
                self.fps_update.emit(frame_count / elapsed)
                frame_count = 0
                t_start = time.time()

            self.msleep(16)     # ~60 fps cap

        if self._cap:
            self._cap.release()
        if self._writer:
            self._writer.release()


def enumerate_cameras(max_index: int = 6) -> list[int]:
    """Return list of available camera indices."""
    available = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            available.append(i)
            cap.release()
    return available if available else [0]
