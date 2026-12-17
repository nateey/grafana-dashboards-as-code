"""Small helpers that keep PromQL in dashboards consistent.

Each helper returns a plain string so it can be combined freely.
"""

from __future__ import annotations


def selector(metric: str, **labels: str) -> str:
    """metric{a="1",b=~"x|y"}. A value starting with '~' becomes a regex match."""
    if not labels:
        return metric
    parts = []
    for key, value in sorted(labels.items()):
        if value.startswith("~"):
            parts.append(f'{key}=~"{value[1:]}"')
        elif value.startswith("!"):
            parts.append(f'{key}!="{value[1:]}"')
        else:
            parts.append(f'{key}="{value}"')
    return f"{metric}{{{','.join(parts)}}}"


def one_per(expr: str, *keys: str) -> str:
    """Collapse duplicate series to one value per entity.

    Exporters behind a failover pair briefly publish the same series twice.
    Taking max per entity first keeps counts and sums honest.
    """
    return f"max by ({', '.join(keys)}) ({expr})"


def rate(expr: str, window: str = "$__rate_interval") -> str:
    return f"rate({expr}[{window}])"


def sum_by(expr: str, *keys: str) -> str:
    if not keys:
        return f"sum({expr})"
    return f"sum by ({', '.join(keys)}) ({expr})"


def ratio(numerator: str, denominator: str, percent: bool = True) -> str:
    scale = " * 100" if percent else ""
    return f"({numerator}) / clamp_min({denominator}, 1){scale}"


def topk(k: int, expr: str) -> str:
    return f"topk({k}, {expr})"


def count_bad(expr: str, threshold: float, op: str = ">") -> str:
    """Count series breaching a threshold; returns 0 rather than no data."""
    return f"count(({expr}) {op} {threshold}) or vector(0)"


def stale(metric: str, seconds: int = 600, key: str = "instance") -> str:
    """Entities whose newest sample is older than `seconds`."""
    return (
        f"count((time() - max by ({key}) (timestamp({metric}))) > {seconds})"
        " or vector(0)"
    )


def with_label(expr: str, info_metric: str, label: str, on: str = "instance") -> str:
    """Attach a human-readable label from an *_info metric."""
    return f"{expr} * on({on}) group_left({label}) {info_metric}"


def days_until_full(used: str, total: str, window: str = "7d") -> str:
    """Linear projection of when a capacity metric reaches its total."""
    return (
        f"(({total}) - ({used})) / clamp_min(deriv(({used})[{window}:1h]), 1) / 86400"
    )
