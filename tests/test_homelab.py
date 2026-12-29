"""Small experiments exposing mistakes that happy-path flows can miss."""

import tempfile
import unittest
from pathlib import Path

from homelab.firewalls import check
from homelab.monitoring import exporter


class MonitoringTests(unittest.TestCase):
    def test_only_uplink_changes(self):
        healthy = exporter.metrics("healthy")
        down = exporter.metrics("uplink-down")
        self.assertIn('lab_link_up{link="access"} 1', down)
        self.assertIn('lab_link_up{link="uplink"} 0', down)
        self.assertEqual(healthy.replace('uplink"} 1', 'uplink"} 0'), down)

    def test_exposition(self):
        for case in exporter.CASES:
            text = exporter.metrics(case)
            self.assertTrue(text.endswith("\n"))
            self.assertIn("# TYPE lab_link_up gauge", text)
            self.assertEqual(text.count("lab_link_up{"), 2)
            self.assertFalse(any(line.startswith("up{") for line in text.splitlines()))

    def test_demo_address(self):
        self.assertEqual(exporter.ADDRESS, ("127.0.0.1", 9710))


class PolicyTests(unittest.TestCase):
    def test_all_expected_decisions(self):
        rows = check.evaluate()
        self.assertEqual(len(rows), 15)
        for flow, actual, rule in rows:
            with self.subTest(flow=flow):
                self.assertEqual(actual, flow["expected"], rule)

    def test_order_changes_outcome(self):
        flow = dict(source="lab", destination="personal", protocol="tcp", port="445")
        rules = check.read_table(check.HERE / "policy.csv", rules=True)
        broad = dict(rule="bad", source="lab", destination="*", protocol="*",
                     port="*", action="allow")
        self.assertEqual(check.decide([broad, *rules], flow), ("allow", "bad"))
        self.assertEqual(check.decide([*rules, broad], flow), ("deny", "B01"))

    def test_empty_policy_denies(self):
        self.assertEqual(check.decide([], {}), ("deny", "default"))

    def test_reject_bad_inputs(self):
        header = "source,destination,protocol,port,expected\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            for record in ("", "lab,personal,tcp,70000,allow", "*,lab,tcp,1,allow",
                           "lab,personal,udp,53,typo", "lab,personal,tcp,00080,deny"):
                with self.subTest(record=record), self.assertRaises(ValueError):
                    path.write_text(header + record, encoding="utf-8")
                    check.read_table(path, rules=False)


class DashboardTests(unittest.TestCase):
    def test_import_mapping_and_panels(self):
        import json

        path = Path(exporter.__file__).with_name("c891-dashboard.json")
        dashboard = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsNone(dashboard["uid"])
        source = "${" + dashboard["__inputs"][0]["name"] + "}"
        panels = dashboard["panels"]
        self.assertEqual(len(panels), 4)
        self.assertEqual(len({p["id"] for p in panels}), 4)
        occupied = set()
        for panel in panels:
            box = panel["gridPos"]
            self.assertLessEqual(box["x"] + box["w"], 24)
            cells = {(x, y) for x in range(box["x"], box["x"] + box["w"])
                     for y in range(box["y"], box["y"] + box["h"])}
            self.assertFalse(occupied.intersection(cells))
            occupied.update(cells)
            self.assertEqual(panel["datasource"]["uid"], source)
            self.assertEqual(panel["targets"][0]["datasource"]["uid"], source)
            self.assertIn("job=", panel["targets"][0]["expr"])
