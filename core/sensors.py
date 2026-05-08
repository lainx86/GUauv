"""
Sensors module — ROV Dashboard
Re-exports and wraps telemetry for individual sensor consumers.
"""
from .telemetry import TelemetryThread

__all__ = ["TelemetryThread"]
