"""
Trajectory Map Panel — ROV Dashboard
2D animated path visualization using PyQtGraph.
"""
import time
import csv
from pathlib import Path
import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem, QSizePolicy
)


# Emerald theme for PyQtGraph
pg.setConfigOption("background", "#080f0d")
pg.setConfigOption("foreground", "#6b8f82")


class TrajectoryPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panelCard")

        self._xs: list[float] = [0.0]
        self._ys: list[float] = [0.0]
        self._timestamps: list[float] = [time.time()]

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # Header
        hdr = QHBoxLayout()
        t = QLabel("TRAJECTORY MAP")
        t.setObjectName("panelTitle")
        hdr.addWidget(t)
        hdr.addStretch()

        reset_btn = QPushButton("↺ Reset")
        reset_btn.setFixedWidth(70)
        reset_btn.clicked.connect(self.reset)
        hdr.addWidget(reset_btn)

        export_btn = QPushButton("⬇ Export")
        export_btn.setFixedWidth(70)
        export_btn.clicked.connect(self.export_csv)
        hdr.addWidget(export_btn)

        layout.addLayout(hdr)

        # PyQtGraph plot
        self._plot_widget = pg.PlotWidget()
        self._plot_widget.setAspectLocked(True)
        self._plot_widget.showGrid(x=True, y=True, alpha=0.2)
        self._plot_widget.getPlotItem().getAxis("left").setPen(pg.mkPen("#1a3a2e"))
        self._plot_widget.getPlotItem().getAxis("bottom").setPen(pg.mkPen("#1a3a2e"))
        self._plot_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )

        # Grid lines color
        self._plot_widget.getPlotItem().getAxis("left").setTextPen(pg.mkPen("#6b8f82"))
        self._plot_widget.getPlotItem().getAxis("bottom").setTextPen(pg.mkPen("#6b8f82"))

        # Set a fixed initial view range to avoid near-zero float precision issues
        self._plot_widget.setXRange(-2, 2, padding=0)
        self._plot_widget.setYRange(-2, 2, padding=0)
        self._plot_widget.enableAutoRange(enable=False)

        # Path line
        self._path_line = self._plot_widget.plot(
            [0], [0],
            pen=pg.mkPen(color="#34d399", width=2),
            antialias=True,
        )

        # Start marker S
        self._start_scatter = pg.ScatterPlotItem(
            size=14,
            pen=pg.mkPen(color="#34d399", width=2),
            brush=pg.mkBrush(color="#122a22"),
        )
        self._start_scatter.setData([0], [0])
        self._plot_widget.addItem(self._start_scatter)

        # Current position marker
        self._pos_scatter = pg.ScatterPlotItem(
            size=12,
            pen=pg.mkPen(color="#fbbf24", width=2),
            brush=pg.mkBrush(color="#fbbf24"),
        )
        self._plot_widget.addItem(self._pos_scatter)

        # S label
        self._s_text = pg.TextItem("S", color="#34d399", anchor=(0.5, 1.2))
        self._s_text.setPos(0, 0)
        self._plot_widget.addItem(self._s_text)

        # E label (current pos)
        self._e_text = pg.TextItem("E", color="#fbbf24", anchor=(0.5, 1.2))
        self._e_text.setPos(0, 0)
        self._plot_widget.addItem(self._e_text)

        layout.addWidget(self._plot_widget, 1)

        # Coordinate display
        coord_row = QHBoxLayout()
        self._coord_lbl = QLabel("X: 0.0000   Y: 0.0000")
        self._coord_lbl.setObjectName("dataLabel")
        coord_row.addWidget(self._coord_lbl)
        coord_row.addStretch()
        self._dist_lbl = QLabel("Dist: 0.00 m")
        self._dist_lbl.setObjectName("dataLabel")
        coord_row.addWidget(self._dist_lbl)
        layout.addLayout(coord_row)

        # Log list (last 5 positions)
        self._log = QListWidget()
        self._log.setMaximumHeight(72)
        layout.addWidget(self._log)

    # ── Public API ──────────────────────────────────────────────
    @pyqtSlot(dict)
    def update_telemetry(self, data: dict):
        x = data.get("x", 0.0)
        y = data.get("y", 0.0)
        ts = data.get("timestamp", time.time())

        self._xs.append(x)
        self._ys.append(y)
        self._timestamps.append(ts)

        # Keep max 2000 points
        if len(self._xs) > 2000:
            self._xs = self._xs[-2000:]
            self._ys = self._ys[-2000:]
            self._timestamps = self._timestamps[-2000:]

        self._redraw(x, y)

    def reset(self):
        self._xs = [0.0]
        self._ys = [0.0]
        self._timestamps = [time.time()]
        self._plot_widget.setXRange(-2, 2, padding=0)
        self._plot_widget.setYRange(-2, 2, padding=0)
        self._redraw(0.0, 0.0)
        self._log.clear()

    def export_csv(self):
        Path("exports").mkdir(exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")
        fp = f"exports/trajectory_{ts}.csv"
        with open(fp, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["timestamp", "x", "y"])
            for t_, x_, y_ in zip(self._timestamps, self._xs, self._ys):
                w.writerow([time.strftime("%H:%M:%S", time.localtime(t_)), x_, y_])

    # ── Internal ─────────────────────────────────────────────────
    def _redraw(self, x: float, y: float):
        self._path_line.setData(self._xs, self._ys)
        self._pos_scatter.setData([x], [y])
        self._e_text.setPos(x, y)
        self._coord_lbl.setText(f"X: {x:.4f}   Y: {y:.4f}")

        # Auto-expand view if path goes beyond current range
        if len(self._xs) > 5:
            margin = 0.5
            x_min = min(self._xs) - margin
            x_max = max(self._xs) + margin
            y_min = min(self._ys) - margin
            y_max = max(self._ys) + margin
            self._plot_widget.setXRange(x_min, x_max, padding=0)
            self._plot_widget.setYRange(y_min, y_max, padding=0)

        dist = float(np.sqrt(x ** 2 + y ** 2))
        self._dist_lbl.setText(f"Dist: {dist:.2f} m")

        # Log entry every 10 points
        if len(self._xs) % 10 == 0:
            item = QListWidgetItem(
                f"({x:.3f}, {y:.3f})  @{time.strftime('%H:%M:%S')}"
            )
            item.setForeground(QColor("#6b8f82"))
            self._log.insertItem(0, item)
            if self._log.count() > 6:
                self._log.takeItem(self._log.count() - 1)
