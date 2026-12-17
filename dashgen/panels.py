"""Panel builders. Each panel renders to the dict Grafana expects."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

GREEN = "green"
AMBER = "#FF9830"
RED = "red"
BLUE = "#3274D9"


@dataclass(frozen=True)
class Threshold:
    value: float | None
    color: str

    def to_dict(self) -> dict[str, Any]:
        return {"value": self.value, "color": self.color}


def traffic_light(amber: float, red: float) -> list[Threshold]:
    """Green below `amber`, amber below `red`, red at or above `red`."""
    return [Threshold(None, GREEN), Threshold(amber, AMBER), Threshold(red, RED)]


def zero_is_good() -> list[Threshold]:
    """For counts of problems: 0 is green, anything else is red."""
    return [Threshold(None, GREEN), Threshold(1, RED)]


@dataclass
class Target:
    expr: str
    legend: str = ""
    instant: bool = False
    ref_id: str = "A"

    def to_dict(self, datasource: dict[str, str]) -> dict[str, Any]:
        return {
            "refId": self.ref_id,
            "expr": self.expr,
            "legendFormat": self.legend or "__auto",
            "instant": self.instant,
            "range": not self.instant,
            "datasource": datasource,
        }


@dataclass
class Panel:
    title: str
    targets: list[Target | str] = field(default_factory=list)
    width: int = 6
    height: int = 4
    unit: str = "short"
    description: str = ""
    decimals: int | None = None
    thresholds: list[Threshold] = field(default_factory=lambda: [Threshold(None, GREEN)])
    links: list[dict[str, str]] = field(default_factory=list)

    panel_type = "stat"
    instant_default = False

    def _targets(self, datasource: dict[str, str]) -> list[dict[str, Any]]:
        out = []
        for index, target in enumerate(self.targets):
            if isinstance(target, str):
                target = Target(target, instant=self.instant_default)
            target.ref_id = chr(ord("A") + index)
            out.append(target.to_dict(datasource))
        return out

    def field_config(self) -> dict[str, Any]:
        defaults: dict[str, Any] = {
            "unit": self.unit,
            "thresholds": {
                "mode": "absolute",
                "steps": [t.to_dict() for t in self.thresholds],
            },
        }
        if self.decimals is not None:
            defaults["decimals"] = self.decimals
        return {"defaults": defaults, "overrides": []}

    def options(self) -> dict[str, Any]:
        return {}

    def to_dict(self, panel_id: int, grid: dict[str, int], datasource: dict[str, str]) -> dict[str, Any]:
        return {
            "id": panel_id,
            "type": self.panel_type,
            "title": self.title,
            "description": self.description,
            "gridPos": grid,
            "datasource": datasource,
            "targets": self._targets(datasource),
            "fieldConfig": self.field_config(),
            "options": self.options(),
            "links": self.links,
        }


@dataclass
class Stat(Panel):
    color_mode: str = "background"
    graph: bool = False

    panel_type = "stat"
    instant_default = True

    def options(self) -> dict[str, Any]:
        return {
            "colorMode": self.color_mode,
            "graphMode": "area" if self.graph else "none",
            "justifyMode": "center",
            "textMode": "value",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
        }


@dataclass
class Gauge(Panel):
    minimum: float = 0
    maximum: float = 100
    unit: str = "percent"

    panel_type = "gauge"
    instant_default = True

    def field_config(self) -> dict[str, Any]:
        config = super().field_config()
        config["defaults"].update({"min": self.minimum, "max": self.maximum})
        return config

    def options(self) -> dict[str, Any]:
        return {
            "showThresholdMarkers": True,
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
        }


@dataclass
class TimeSeries(Panel):
    width: int = 12
    height: int = 8
    stack: bool = False
    fill: int = 10

    panel_type = "timeseries"

    def field_config(self) -> dict[str, Any]:
        config = super().field_config()
        config["defaults"]["custom"] = {
            "drawStyle": "line",
            "lineWidth": 1,
            "fillOpacity": self.fill,
            "showPoints": "never",
            "spanNulls": False,
            "stacking": {"mode": "normal" if self.stack else "none"},
        }
        return config

    def options(self) -> dict[str, Any]:
        return {
            "legend": {"displayMode": "table", "placement": "bottom", "calcs": ["lastNotNull", "max"]},
            "tooltip": {"mode": "multi", "sort": "desc"},
        }


@dataclass
class Table(Panel):
    width: int = 24
    height: int = 8
    columns: dict[str, str] = field(default_factory=dict)
    hide: list[str] = field(default_factory=lambda: ["Time", "__name__", "job"])
    sort_by: str | None = None

    panel_type = "table"
    instant_default = True

    def options(self) -> dict[str, Any]:
        options: dict[str, Any] = {"showHeader": True, "cellHeight": "sm"}
        if self.sort_by:
            options["sortBy"] = [{"displayName": self.sort_by, "desc": True}]
        return options

    def to_dict(self, panel_id: int, grid: dict[str, int], datasource: dict[str, str]) -> dict[str, Any]:
        panel = super().to_dict(panel_id, grid, datasource)
        for target in panel["targets"]:
            target["format"] = "table"
        panel["transformations"] = [
            {"id": "merge", "options": {}},
            {
                "id": "organize",
                "options": {
                    "excludeByName": {name: True for name in self.hide},
                    "renameByName": self.columns,
                },
            },
        ]
        return panel
