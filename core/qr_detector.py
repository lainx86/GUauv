"""
QR Code Detector — ROV Dashboard
Detects and validates QR codes from camera frames.
"""
import cv2
import re
import time
import numpy as np
from dataclasses import dataclass, field
from PyQt6.QtCore import QObject, pyqtSignal


SIDE_PATTERN = re.compile(r"(?:SIDE[-_\s]?)?([A-D])", re.IGNORECASE)


@dataclass
class QRResult:
    raw: str = ""
    side: str = "?"
    valid: bool = False
    timestamp: float = field(default_factory=time.time)
    confidence: float = 0.0

    def timestamp_str(self) -> str:
        return time.strftime("%H:%M:%S", time.localtime(self.timestamp))


class QRDetector(QObject):
    """Wraps cv2.QRCodeDetector and emits signals on detection."""
    qr_detected = pyqtSignal(object)    # QRResult

    def __init__(self, parent=None):
        super().__init__(parent)
        self._detector = cv2.QRCodeDetector()
        self._last_data: str = ""
        self._cooldown: float = 1.5     # seconds between same QR
        self._last_time: float = 0.0

    # ── Public API ──────────────────────────────────────────────
    def process_frame(self, frame: np.ndarray) -> tuple[np.ndarray, QRResult | None]:
        """
        Run detection on a BGR frame.
        Returns (annotated_frame, QRResult | None).
        """
        data, pts, _ = self._detector.detectAndDecode(frame)
        annotated = frame.copy()
        result = None

        if data and pts is not None:
            pts_i = pts.astype(int).reshape(-1, 2)
            # Draw bounding box
            cv2.polylines(annotated, [pts_i], True, (52, 211, 153), 2)

            now = time.time()
            if data != self._last_data or (now - self._last_time) > self._cooldown:
                self._last_data = data
                self._last_time = now
                result = self._parse(data)
                self.qr_detected.emit(result)

        return annotated, result

    # ── Internal ────────────────────────────────────────────────
    def _parse(self, data: str) -> QRResult:
        side = "?"
        valid = False
        confidence = 0.0

        m = SIDE_PATTERN.search(data)
        if m:
            side = m.group(1).upper()
            valid = True
            confidence = 1.0
        elif len(data) == 1 and data.upper() in "ABCD":
            side = data.upper()
            valid = True
            confidence = 0.9
        else:
            # Try to extract any A-D character
            for ch in data.upper():
                if ch in "ABCD":
                    side = ch
                    valid = True
                    confidence = 0.6
                    break

        return QRResult(
            raw=data,
            side=side,
            valid=valid,
            timestamp=time.time(),
            confidence=confidence,
        )
