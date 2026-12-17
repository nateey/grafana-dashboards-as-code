"""Linux host overview built on node-exporter metrics."""

from dashgen import Dashboard, DatasourceVariable, QueryVariable, Row, Stat, Table, TimeSeries
from dashgen import promql as q
from dashgen.panels import Gauge, traffic_light, zero_is_good

NODE = 'job="node", instance=~"$instance"'
UP = f"up{{{NODE}}}"
CPU_BUSY = (
    f'100 - (avg by (instance) (rate(node_cpu_seconds_total{{mode="idle", {NODE}}}[$__rate_interval])) * 100)'
)
MEM_USED = (
    f"(1 - node_memory_MemAvailable_bytes{{{NODE}}} / node_memory_MemTotal_bytes{{{NODE}}}) * 100"
)
DISK_USED = (
    f'(1 - node_filesystem_avail_bytes{{fstype!~"tmpfs|overlay", {NODE}}}'
    f' / node_filesystem_size_bytes{{fstype!~"tmpfs|overlay", {NODE}}}) * 100'
)


def build() -> Dashboard:
    board = Dashboard(
        uid="demo-node-overview",
        title="Demo / Node Overview",
        tags=["demo", "linux"],
        variables=[
            DatasourceVariable(),
            QueryVariable("instance", 'label_values(up{job="node"}, instance)'),
        ],
    )
    board.add(
        Stat("Hosts up", [f"sum({UP})"], width=4),
        Stat("Hosts down", [q.count_bad(UP, 1, "<")], width=4, thresholds=zero_is_good()),
        Stat("CPU > 90%", [q.count_bad(CPU_BUSY, 90)], width=4, thresholds=zero_is_good()),
        Stat("Memory > 90%", [q.count_bad(MEM_USED, 90)], width=4, thresholds=zero_is_good()),
        Stat("Disks > 85%", [q.count_bad(DISK_USED, 85)], width=4, thresholds=zero_is_good()),
        Stat("Stale exporters", [q.stale(UP, 300)], width=4, thresholds=zero_is_good()),
        Row(
            "Utilisation",
            [
                Gauge("Busiest CPU", [f"max({CPU_BUSY})"], width=8, thresholds=traffic_light(75, 90)),
                Gauge("Fullest memory", [f"max({MEM_USED})"], width=8, thresholds=traffic_light(80, 90)),
                Gauge("Fullest disk", [f"max({DISK_USED})"], width=8, thresholds=traffic_light(75, 85)),
                TimeSeries("CPU busy", [CPU_BUSY], unit="percent"),
                TimeSeries("Memory used", [MEM_USED], unit="percent"),
            ],
        ),
        Row(
            "Network",
            [
                TimeSeries(
                    "Receive",
                    [q.sum_by(q.rate(f'node_network_receive_bytes_total{{device!="lo", {NODE}}}'), "instance")],
                    unit="Bps",
                ),
                TimeSeries(
                    "Transmit",
                    [q.sum_by(q.rate(f'node_network_transmit_bytes_total{{device!="lo", {NODE}}}'), "instance")],
                    unit="Bps",
                ),
            ],
        ),
        Row(
            "Filesystems",
            [
                Table(
                    "Filesystem usage",
                    [DISK_USED],
                    unit="percent",
                    thresholds=traffic_light(75, 85),
                    columns={"Value": "Used %", "mountpoint": "Mount", "instance": "Host"},
                    hide=["Time", "__name__", "job", "fstype", "device"],
                    sort_by="Used %",
                )
            ],
        ),
    )
    return board
