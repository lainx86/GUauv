"""
Top Information Bar — ROV Dashboard
Fixed top bar with team info and realtime clock.
"""
from PyQt6.QtCore import Qt, QTimer, QDateTime
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QWidget, QVBoxLayout, QSizePolicy
)
from PyQt6.QtGui import QFont


class TopBar(QFrame):
    def __init__(
        self,
        team_name: str = "TEAM ROV",
        university: str = "Universitas Diponegoro",
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("topBar")
        self.setFixedHeight(56)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(0)

        # ── Left: Logo + Team Name ───────────────────────────────
        left = QWidget()
        left.setObjectName("topBarLeft")
        left_layout = QHBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # Pulse indicator dot
        self._dot = QLabel("●")
        self._dot.setStyleSheet("color: #34d399; font-size: 10px;")
        self._dot_visible = True
        left_layout.addWidget(self._dot)

        team_lbl = QLabel(team_name.upper())
        team_lbl.setObjectName("teamLabel")
        left_layout.addWidget(team_lbl)

        sep = QLabel("│")
        sep.setStyleSheet("color: #1a3a2e; font-size: 18px;")
        left_layout.addWidget(sep)

        uni_lbl = QLabel(university)
        uni_lbl.setObjectName("uniLabel")
        left_layout.addWidget(uni_lbl)

        left_layout.addStretch()
        layout.addWidget(left, 1)

        # ── Center: System title ──────────────────────────────────
        center = QLabel("◈  ROV MONITORING SYSTEM  ◈")
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.setStyleSheet("""
            font-size: 13px;
            font-weight: 700;
            color: #6b8f82;
            letter-spacing: 3px;
        """)
        layout.addWidget(center, 2)

        # ── Right: Date + Clock ───────────────────────────────────
        right = QWidget()
        right_layout = QHBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)
        right_layout.addStretch()

        self._day_lbl = QLabel()
        self._day_lbl.setObjectName("uniLabel")
        right_layout.addWidget(self._day_lbl)

        sep2 = QLabel("│")
        sep2.setStyleSheet("color: #1a3a2e; font-size: 18px;")
        right_layout.addWidget(sep2)

        self._date_lbl = QLabel()
        self._date_lbl.setObjectName("uniLabel")
        right_layout.addWidget(self._date_lbl)

        sep3 = QLabel("│")
        sep3.setStyleSheet("color: #1a3a2e; font-size: 18px;")
        right_layout.addWidget(sep3)

        self._clock_lbl = QLabel()
        self._clock_lbl.setObjectName("clockLabel")
        right_layout.addWidget(self._clock_lbl)

        layout.addWidget(right, 1)

        # ── Timer for realtime clock ──────────────────────────────
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_clock)
        self._timer.start(1000)
        self._update_clock()

        # Pulse timer
        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._pulse)
        self._pulse_timer.start(800)

    # ── Slots ────────────────────────────────────────────────────
    def _update_clock(self):
        now = QDateTime.currentDateTime()
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        day_name = days[now.date().dayOfWeek() - 1]
        self._day_lbl.setText(day_name)
        self._date_lbl.setText(now.toString("dd MMM yyyy"))
        self._clock_lbl.setText(now.toString("HH:mm:ss"))

    def _pulse(self):
        self._dot_visible = not self._dot_visible
        self._dot.setStyleSheet(
            f"color: {'#34d399' if self._dot_visible else '#1a3a2e'}; font-size: 10px;"
        )
