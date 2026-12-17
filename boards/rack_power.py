"""Rack power overview for PDUs exposing per-circuit current and power.

Metric names match the simulator in openobserve-metrics-emitter:
pdu_power_watts, pdu_current_amps, pdu_current_limit_amps, pdu_up.
"""

from dashgen import CustomVariable, Dashboard, DatasourceVariable, QueryVariable, Row, Stat, Table, TimeSeries
from dashgen import promql as q
from dashgen.panels import Threshold, traffic_light, zero_is_good

SITE = 'site=~"$site"'
POWER = f"pdu_power_watts{{{SITE}}}"
CURRENT = f"pdu_current_amps{{{SITE}}}"
LIMIT = f"pdu_current_limit_amps{{{SITE}}}"
LOAD_PCT = f"{q.one_per(CURRENT, 'pdu', 'circuit')} / on(pdu, circuit) {q.one_per(LIMIT, 'pdu', 'circuit')} * 100"


def build() -> Dashboard:
    board = Dashboard(
        uid="demo-rack-power",
        title="Demo / Rack Power",
        tags=["demo", "power"],
        refresh="30s",
        variables=[
            DatasourceVariable(),
            QueryVariable("site", "label_values(pdu_up, site)"),
            CustomVariable("budget_kw", ["40", "60", "80"], label="Budget (kW)"),
        ],
    )
    board.add(
        Stat("Total draw", [f"sum({q.one_per(POWER, 'pdu', 'circuit')}) / 1000"], unit="kwatt", decimals=1, width=6),
        Stat(
            "Budget used",
            [f"sum({q.one_per(POWER, 'pdu', 'circuit')}) / 1000 / $budget_kw * 100"],
            unit="percent",
            width=6,
            thresholds=traffic_light(70, 85),
        ),
        Stat("PDUs offline", [q.count_bad(f"pdu_up{{{SITE}}}", 1, "<")], width=6, thresholds=zero_is_good()),
        Stat("Circuits > 80%", [q.count_bad(LOAD_PCT, 80)], width=6, thresholds=zero_is_good()),
        Row(
            "Trends",
            [
                TimeSeries("Draw per PDU", [q.sum_by(q.one_per(POWER, "pdu", "circuit"), "pdu")], unit="watt", stack=True),
                TimeSeries(
                    "Circuit load",
                    [LOAD_PCT],
                    unit="percent",
                    thresholds=[Threshold(None, "green"), Threshold(80, "red")],
                ),
            ],
        ),
        Row(
            "Circuits",
            [
                Table(
                    "Busiest circuits",
                    [q.topk(15, LOAD_PCT)],
                    unit="percent",
                    thresholds=traffic_light(70, 80),
                    columns={"Value": "Load %", "pdu": "PDU", "circuit": "Circuit"},
                    sort_by="Load %",
                )
            ],
        ),
    )
    return board
