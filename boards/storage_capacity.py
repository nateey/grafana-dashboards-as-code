"""Storage capacity board with a days-until-full projection."""

from dashgen import Dashboard, DatasourceVariable, QueryVariable, Row, Stat, TimeSeries
from dashgen import promql as q
from dashgen.panels import Threshold, traffic_light

FS = 'job="node", fstype!~"tmpfs|overlay", instance=~"$instance"'
SIZE = f"sum(node_filesystem_size_bytes{{{FS}}})"
FREE = f"sum(node_filesystem_avail_bytes{{{FS}}})"
USED = f"({SIZE} - {FREE})"

# Below 30 days is red, below 90 amber; a long runway is green.
RUNWAY = [Threshold(None, "red"), Threshold(30, "#FF9830"), Threshold(90, "green")]


def build() -> Dashboard:
    board = Dashboard(
        uid="demo-storage-capacity",
        title="Demo / Storage Capacity",
        tags=["demo", "storage"],
        time_from="now-7d",
        variables=[DatasourceVariable(), QueryVariable("instance", 'label_values(up{job="node"}, instance)')],
    )
    board.add(
        Stat("Raw capacity", [SIZE], unit="bytes", width=6),
        Stat("Used", [q.ratio(USED, SIZE)], unit="percent", width=6, thresholds=traffic_light(70, 85)),
        Stat("Free", [FREE], unit="bytes", width=6),
        Stat("Days until full", [q.days_until_full(USED, SIZE)], unit="d", decimals=0, width=6, thresholds=RUNWAY),
        Row(
            "Growth",
            [
                TimeSeries("Used vs capacity", [USED, SIZE], unit="bytes", width=24, fill=0),
                TimeSeries("Daily growth", [f"deriv({USED}[1d:1h]) * 86400"], unit="bytes", width=24),
            ],
        ),
    )
    return board
