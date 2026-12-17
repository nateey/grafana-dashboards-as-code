"""Dashboard model with automatic grid layout."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Union

from .panels import Panel

GRID_WIDTH = 24


@dataclass
class Row:
    title: str
    panels: list[Panel] = field(default_factory=list)
    collapsed: bool = False


Item = Union[Panel, Row]


class Layout:
    """Places panels left to right, wrapping at 24 columns."""

    def __init__(self) -> None:
        self.x = 0
        self.y = 0
        self.line_height = 0

    def newline(self) -> None:
        if self.x:
            self.y += self.line_height
        self.x = 0
        self.line_height = 0

    def place(self, width: int, height: int) -> dict[str, int]:
        width = min(width, GRID_WIDTH)
        if self.x + width > GRID_WIDTH:
            self.newline()
        grid = {"x": self.x, "y": self.y, "w": width, "h": height}
        self.x += width
        self.line_height = max(self.line_height, height)
        return grid


@dataclass
class Dashboard:
    uid: str
    title: str
    items: list[Item] = field(default_factory=list)
    variables: list[Any] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    refresh: str = "1m"
    time_from: str = "now-6h"
    datasource_var: str = "datasource"
    timezone: str = "browser"
    description: str = ""

    def add(self, *items: Item) -> "Dashboard":
        self.items.extend(items)
        return self

    @property
    def datasource(self) -> dict[str, str]:
        return {"type": "prometheus", "uid": f"${{{self.datasource_var}}}"}

    def _render_panels(self) -> list[dict[str, Any]]:
        layout = Layout()
        rendered: list[dict[str, Any]] = []
        next_id = 1

        def emit(panel: Panel) -> dict[str, Any]:
            nonlocal next_id
            grid = layout.place(panel.width, panel.height)
            out = panel.to_dict(next_id, grid, self.datasource)
            next_id += 1
            return out

        for item in self.items:
            if isinstance(item, Row):
                layout.newline()
                row = {
                    "id": next_id,
                    "type": "row",
                    "title": item.title,
                    "collapsed": item.collapsed,
                    "gridPos": {"x": 0, "y": layout.y, "w": GRID_WIDTH, "h": 1},
                    "panels": [],
                }
                next_id += 1
                layout.y += 1
                rendered.append(row)
                children = [emit(p) for p in item.panels]
                if item.collapsed:
                    row["panels"] = children
                else:
                    rendered.extend(children)
                layout.newline()
            else:
                rendered.append(emit(item))
        return rendered

    def validate(self) -> list[str]:
        problems = []
        titles: set[str] = set()
        for panel in self.all_panels():
            if not panel.targets:
                problems.append(f"panel '{panel.title}' has no queries")
            if panel.title in titles:
                problems.append(f"duplicate panel title '{panel.title}'")
            titles.add(panel.title)
        names = [v.name for v in self.variables]
        if len(names) != len(set(names)):
            problems.append("duplicate variable names")
        return problems

    def all_panels(self) -> list[Panel]:
        panels: list[Panel] = []
        for item in self.items:
            panels.extend(item.panels if isinstance(item, Row) else [item])
        return panels

    def to_dict(self) -> dict[str, Any]:
        return {
            "uid": self.uid,
            "title": self.title,
            "description": self.description,
            "tags": self.tags,
            "timezone": self.timezone,
            "refresh": self.refresh,
            "time": {"from": self.time_from, "to": "now"},
            "schemaVersion": 39,
            "editable": False,
            "graphTooltip": 1,
            "templating": {"list": [v.to_dict() for v in self.variables]},
            "panels": self._render_panels(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=False) + "\n"

    def write(self, directory: str | Path) -> Path:
        problems = self.validate()
        if problems:
            raise ValueError(f"{self.uid}: " + "; ".join(problems))
        path = Path(directory) / f"{self.uid}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json(), encoding="utf-8")
        return path
