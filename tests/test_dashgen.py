import json
import tempfile
import unittest
from pathlib import Path

from dashgen import Dashboard, Row, Stat, Table, TimeSeries
from dashgen import promql as q
from dashgen.__main__ import load_dashboards, main
from dashgen.dashboard import Layout

BOARDS = Path(__file__).resolve().parent.parent / "boards"


class LayoutTest(unittest.TestCase):
    def test_wraps_at_24_columns(self):
        layout = Layout()
        self.assertEqual(layout.place(12, 4), {"x": 0, "y": 0, "w": 12, "h": 4})
        self.assertEqual(layout.place(12, 6), {"x": 12, "y": 0, "w": 12, "h": 6})
        self.assertEqual(layout.place(6, 4), {"x": 0, "y": 6, "w": 6, "h": 4})

    def test_rows_start_on_new_line(self):
        board = Dashboard("t", "T").add(Stat("a", ["1"], width=6), Row("r", [Stat("b", ["2"])]))
        panels = board.to_dict()["panels"]
        self.assertEqual(panels[1]["type"], "row")
        self.assertEqual(panels[1]["gridPos"]["y"], 4)
        self.assertEqual(panels[2]["gridPos"], {"x": 0, "y": 5, "w": 6, "h": 4})

    def test_collapsed_row_nests_children(self):
        board = Dashboard("t", "T").add(Row("r", [Stat("b", ["2"])], collapsed=True))
        panels = board.to_dict()["panels"]
        self.assertEqual(len(panels), 1)
        self.assertEqual(len(panels[0]["panels"]), 1)


class PanelTest(unittest.TestCase):
    def test_ids_unique_and_ref_ids_sequential(self):
        board = Dashboard("t", "T").add(TimeSeries("a", ["x", "y"]), Stat("b", ["z"]))
        panels = board.to_dict()["panels"]
        self.assertEqual([p["id"] for p in panels], [1, 2])
        self.assertEqual([t["refId"] for t in panels[0]["targets"]], ["A", "B"])

    def test_stat_is_instant_timeseries_is_range(self):
        board = Dashboard("t", "T").add(Stat("a", ["x"]), TimeSeries("b", ["y"]))
        stat, series = board.to_dict()["panels"]
        self.assertTrue(stat["targets"][0]["instant"])
        self.assertFalse(series["targets"][0]["instant"])

    def test_table_uses_table_format_and_renames(self):
        board = Dashboard("t", "T").add(Table("a", ["x"], columns={"Value": "Load"}))
        panel = board.to_dict()["panels"][0]
        self.assertEqual(panel["targets"][0]["format"], "table")
        organize = panel["transformations"][1]["options"]
        self.assertEqual(organize["renameByName"], {"Value": "Load"})

    def test_validation_catches_empty_and_duplicate(self):
        board = Dashboard("t", "T").add(Stat("a", []), Stat("a", ["1"]))
        problems = board.validate()
        self.assertEqual(len(problems), 2)
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            board.write(tmp)


class PromqlTest(unittest.TestCase):
    def test_selector(self):
        self.assertEqual(q.selector("up", job="node", instance="~a|b"), 'up{instance=~"a|b",job="node"}')

    def test_one_per(self):
        self.assertEqual(q.one_per("m", "a", "b"), "max by (a, b) (m)")

    def test_count_bad_never_empty(self):
        self.assertTrue(q.count_bad("m", 5).endswith("or vector(0)"))


class ExampleBoardsTest(unittest.TestCase):
    def test_all_examples_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["build", str(BOARDS), "-o", tmp]), 0)
            files = sorted(Path(tmp).glob("*.json"))
            self.assertEqual(len(files), 3)
            for path in files:
                data = json.loads(path.read_text())
                self.assertTrue(data["panels"])

    def test_uids_unique(self):
        uids = [d.uid for p in BOARDS.glob("*.py") for d in load_dashboards(p)]
        self.assertEqual(len(uids), len(set(uids)))


if __name__ == "__main__":
    unittest.main()
