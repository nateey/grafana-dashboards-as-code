"""Dashboard template variables."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DatasourceVariable:
    name: str = "datasource"
    plugin: str = "prometheus"
    label: str = "Data source"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "type": "datasource",
            "query": self.plugin,
            "hide": 0,
        }


@dataclass
class QueryVariable:
    name: str
    query: str
    label: str = ""
    multi: bool = True
    include_all: bool = True
    regex: str = ""
    datasource_var: str = "datasource"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label or self.name.title(),
            "type": "query",
            "datasource": {"type": "prometheus", "uid": f"${{{self.datasource_var}}}"},
            "query": {"query": self.query, "refId": "var"},
            "refresh": 2,
            "regex": self.regex,
            "multi": self.multi,
            "includeAll": self.include_all,
            "allValue": ".*" if self.include_all else None,
            "sort": 1,
            "hide": 0,
        }


@dataclass
class CustomVariable:
    name: str
    values: list[str] = field(default_factory=list)
    label: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label or self.name.title(),
            "type": "custom",
            "query": ",".join(self.values),
            "options": [
                {"text": v, "value": v, "selected": i == 0} for i, v in enumerate(self.values)
            ],
            "current": {"text": self.values[0], "value": self.values[0]} if self.values else {},
            "hide": 0,
        }
