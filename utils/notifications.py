"""
Notification popup — ROV Dashboard
Mini overlay popup at bottom-right corner.
"""
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QLabel, QWidget, QVBoxLayout, QGraphicsOpacityEffect


_COLORS = {
    "info":    ("#34d399", "rgba(52,211,153,0.12)", "rgba(52,211,153,0.4)"),
    "warning": ("#fbbf24", "rgba(251,191,36,0.12)",  "rgba(251,191,36,0.4)"),
    "error":   ("#fb7185", "rgba(251,113,133,0.12)", "rgba(251,113,133,0.4)"),
}


class NotificationPopup(QWidget):
    def __init__(self, parent: QWidget, message: str, level: str = "info", duration: int = 3000):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.SubWindow)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        text_color, bg_color, border_color = _COLORS.get(level, _COLORS["info"])

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {bg_color};
                border: 1px solid {border_color};
                border-radius: 10px;
                padding: 10px 16px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)

        lbl = QLabel(message, self)
        lbl.setStyleSheet(f"""
            font-family: 'Inter', sans-serif;
            font-size: 12px;
            font-weight: 600;
            color: {text_color};
            background: transparent;
            border: none;
        """)
        lbl.setWordWrap(True)
        layout.addWidget(lbl)
        self.adjustSize()

        # Opacity animation
        self._effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._effect)
        self._effect.setOpacity(0.0)

        self._anim_in = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim_in.setDuration(300)
        self._anim_in.setStartValue(0.0)
        self._anim_in.setEndValue(1.0)
        self._anim_in.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._anim_out = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim_out.setDuration(400)
        self._anim_out.setStartValue(1.0)
        self._anim_out.setEndValue(0.0)
        self._anim_out.setEasingCurve(QEasingCurve.Type.InCubic)
        self._anim_out.finished.connect(self.deleteLater)

        self._reposition()
        self.show()
        self._anim_in.start()

        QTimer.singleShot(duration, self._dismiss)

    def _reposition(self):
        if self.parent():
            pw = self.parent().width()
            ph = self.parent().height()
            self.move(pw - self.width() - 20, ph - self.height() - 60)

    def _dismiss(self):
        self._anim_out.start()


class NotificationManager:
    """Helper to show stacked notifications on a parent widget."""
    def __init__(self, parent: QWidget):
        self._parent = parent
        self._stack: list[NotificationPopup] = []

    def show(self, message: str, level: str = "info", duration: int = 3000):
        popup = NotificationPopup(self._parent, message, level, duration)
        pw = self._parent.width()
        ph = self._parent.height()
        offset = sum(p.height() + 8 for p in self._stack if not p.isHidden())
        popup.move(pw - popup.width() - 20, ph - popup.height() - 60 - offset)
        self._stack.append(popup)
        popup.destroyed.connect(lambda: self._stack.remove(popup) if popup in self._stack else None)
