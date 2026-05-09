"""
Main Dashboard Window — ROV Dashboard
Main window with grid layout, keyboard shortcuts, and animation.
"""
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QGridLayout,
    QSizePolicy, QGraphicsOpacityEffect
)

from ui.top_bar       import TopBar
from ui.status_bar    import FooterStatusBar
from ui.camera_panel  import CameraPanel
from ui.qr_panel      import QRPanel
from ui.altitude_panel import AltitudePanel
from ui.trajectory_panel import TrajectoryPanel
from ui.rov_panel     import ROVPanel
from core.telemetry   import TelemetryThread
from utils.notifications import NotificationManager


class Dashboard(QMainWindow):
    def __init__(
        self,
        team_name: str = "TEAM ROV",
        university: str = "Universitas Diponegoro",
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle(f"ROV Monitoring System — {team_name}")
        self.showFullScreen()

        self._mission_active = False
        self._telemetry = TelemetryThread(self)
        self._telemetry.set_mission(False)

        self._build_ui(team_name, university)
        self._connect_signals()
        self._register_shortcuts()
        self._start_fade_in()

        self._telemetry.start_telemetry()
        self._notif = NotificationManager(self.centralWidget())
        QTimer.singleShot(1500, lambda: self._notif.show("ROV System Online", "info"))
        QTimer.singleShot(2800, lambda: self._notif.show("Webcam 1 → QR Scanner  |  Webcam 2 → Bottom Pool", "info", 4000))

    # ── UI Construction ──────────────────────────────────────────
    def _build_ui(self, team_name: str, university: str):
        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Top bar
        self._top_bar = TopBar(team_name, university)
        root.addWidget(self._top_bar)

        # Main grid
        grid_widget = QWidget()
        grid_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._grid = QGridLayout(grid_widget)
        self._grid.setContentsMargins(8, 8, 8, 8)
        self._grid.setSpacing(8)

        # ── Row 0: Camera1 (QR Scan) | Camera2 (Bottom Pool) | QR Results ─
        self._cam1 = CameraPanel(
            "WEBCAM 1", "(QR Scanner)",
            camera_index=0,
            show_source_selector=False,
            qr_mode=True,          # shows QR scanning badge overlay
        )
        self._cam2 = CameraPanel(
            "WEBCAM 2", "(Bottom Pool Cam)",
            camera_index=1,
            show_source_selector=False,
            qr_mode=False,
        )
        self._qr = QRPanel()   # shares Webcam 1 feed via signal

        self._grid.addWidget(self._cam1, 0, 0)
        self._grid.addWidget(self._cam2, 0, 1)
        self._grid.addWidget(self._qr,  0, 2)

        # ── Row 1: Altitude | Trajectory | ROV ───────────────────
        self._altitude   = AltitudePanel()
        self._trajectory = TrajectoryPanel()
        self._rov        = ROVPanel()

        self._grid.addWidget(self._altitude,   1, 0)
        self._grid.addWidget(self._trajectory, 1, 1)
        self._grid.addWidget(self._rov,        1, 2)

        # Equal column stretch
        for col in range(3):
            self._grid.setColumnStretch(col, 1)
        # Rows: cameras slightly taller
        self._grid.setRowStretch(0, 5)
        self._grid.setRowStretch(1, 4)

        root.addWidget(grid_widget, 1)

        # Footer
        self._status_bar = FooterStatusBar()
        root.addWidget(self._status_bar)

    # ── Signal Connections ────────────────────────────────────────
    def _connect_signals(self):
        # Telemetry → panels
        self._telemetry.telemetry_update.connect(self._altitude.update_telemetry)
        self._telemetry.telemetry_update.connect(self._trajectory.update_telemetry)
        self._telemetry.telemetry_update.connect(self._rov.update_telemetry)

        # Camera 1 feed → QR detection panel (shared, no extra cam thread)
        self._cam1._thread.frame_ready.connect(self._qr.feed_frame)

    # ── Keyboard Shortcuts ────────────────────────────────────────
    def _register_shortcuts(self):
        # F11: fullscreen toggle
        sc_f11 = QShortcut(QKeySequence("F11"), self)
        sc_f11.activated.connect(self._toggle_fullscreen)

        # Space: mission toggle
        sc_space = QShortcut(QKeySequence("Space"), self)
        sc_space.activated.connect(self._toggle_mission)

        # R: reset trajectory
        sc_r = QShortcut(QKeySequence("R"), self)
        sc_r.activated.connect(self._reset_trajectory)

        # S: snapshot all cameras
        sc_s = QShortcut(QKeySequence("S"), self)
        sc_s.activated.connect(self._snapshot_all)

        # Escape: exit fullscreen
        sc_esc = QShortcut(QKeySequence("Escape"), self)
        sc_esc.activated.connect(self._exit_fullscreen)

    # ── Shortcut Handlers ─────────────────────────────────────────
    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _exit_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()

    def _toggle_mission(self):
        self._mission_active = not self._mission_active
        self._telemetry.set_mission(self._mission_active)
        if self._mission_active:
            self._status_bar.set_mode("MISSION ON", "ok")
            self._notif.show("Mission Started ▶", "info")
        else:
            self._status_bar.set_mode("STANDBY", "warn")
            self._notif.show("Mission Paused ◼", "warning")

    def _reset_trajectory(self):
        self._trajectory.reset()
        self._telemetry.reset_trajectory()
        self._notif.show("Trajectory Reset", "info")

    def _snapshot_all(self):
        self._cam1._take_snapshot()
        self._cam2._take_snapshot()
        self._notif.show("Snapshot Saved", "info")

    # ── Fade-in Animation ─────────────────────────────────────────
    def _start_fade_in(self):
        self._opacity_effect = QGraphicsOpacityEffect(self.centralWidget())
        self.centralWidget().setGraphicsEffect(self._opacity_effect)
        self._opacity_effect.setOpacity(0.0)

        self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity")
        self._fade_anim.setDuration(800)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.start()

    # ── Cleanup ──────────────────────────────────────────────────
    def closeEvent(self, event):
        self._telemetry.stop_telemetry()
        super().closeEvent(event)
