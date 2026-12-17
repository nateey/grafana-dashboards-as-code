"""Build Grafana dashboards from Python instead of hand-editing JSON."""

from .dashboard import Dashboard, Row
from .panels import Gauge, Stat, Table, Threshold, TimeSeries
from .variables import CustomVariable, DatasourceVariable, QueryVariable

__all__ = [
    "Dashboard",
    "Row",
    "Stat",
    "Gauge",
    "TimeSeries",
    "Table",
    "Threshold",
    "QueryVariable",
    "CustomVariable",
    "DatasourceVariable",
]

__version__ = "0.1.0"
