"""Boundary conditions and independently worked values for each design."""

import unittest
from decimal import Decimal as D

from projects.fibre import budget
from projects.routing import failover
from projects.voice import analyse as voice


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.routes = failover.load()

    def test_backup_beats_less_specific_default(self):
        table = failover.install(self.routes, {"wan-a"})
        self.assertEqual(failover.lookup(table, "198.51.100.42").next_hop, "wan-b")
        self.assertEqual(failover.lookup(table, "203.0.113.5").next_hop, "internet")

    def test_restore_primary(self):
        table = failover.install(reversed(self.routes), set())
        self.assertEqual(failover.lookup(table, "198.51.100.42").next_hop, "wan-a")

    def test_dual_outage_with_and_without_guard(self):
        for guard, expected in [(True, "discard"), (False, "internet")]:
            routes = [r for r in self.routes if guard or r.next_hop != "discard"]
            table = failover.install(routes, {"wan-a", "wan-b"})
            self.assertEqual(failover.lookup(table, "198.51.100.42").next_hop, expected)

    def test_no_default(self):
        table = failover.install(self.routes, {"internet"})
        self.assertIsNone(failover.lookup(table, "203.0.113.5"))

    def test_ambiguous_routes(self):
        with self.assertRaises(ValueError):
            failover.install(self.routes * 2, set())


class VoiceTests(unittest.TestCase):
    def test_rollover_at_constant_spacing(self):
        packets = [voice.Packet(65535, 2**32 - 80, 10), voice.Packet(0, 80, 30)]
        result = voice.analyse(packets)
        self.assertEqual((result.span, result.missing, result.jitter_ms[-1]), (2, 0, 0))

    def test_jitter_update(self):
        # Arrival spacing 36 ms minus source spacing 20 ms, divided by 16.
        packets = [voice.Packet(5, 0, 0), voice.Packet(6, 160, 36), voice.Packet(7, 320, 56)]
        self.assertEqual(voice.analyse(packets).jitter_ms, (0, 1, 15 / 16))

    def test_an_early_packet_arriving_late(self):
        result = voice.analyse([voice.Packet(0, 160, 5), voice.Packet(65535, 0, 7)])
        self.assertEqual((result.span, result.missing, result.reordered), (2, 0, 1))

    def test_duplicate_does_not_hide_gap(self):
        result = voice.analyse(voice.load(voice.HERE / "impaired.csv"))
        self.assertEqual((result.unique, result.missing, result.duplicates, result.reordered),
                         (49, 1, 1, 1))
        self.assertEqual(result.gap_percent, 2)

    def test_reject_bad_samples(self):
        for packets in ([], [voice.Packet(1, 2, 50), voice.Packet(2, 162, 40)],
                        [voice.Packet(65536, 0, 2)], [voice.Packet(1, 0, float("nan"))]):
            with self.subTest(packets=packets), self.assertRaises(ValueError):
                voice.analyse(packets)


class FibreTests(unittest.TestCase):
    def setUp(self):
        self.small, self.large, self.bench = budget.rows("paths.csv")
        self.down, self.up = budget.rows("optics.csv")

    def test_32_upstream(self):
        result = budget.calculate(self.small, self.up)
        self.assertEqual((result.loss_max, result.rx_low, result.spare), (24, -23, 1))
        self.assertEqual(result.status, "PASS")

    def test_64_direction_matters(self):
        self.assertEqual(budget.calculate(self.large, self.down).spare, D("0.20"))
        result = budget.calculate(self.large, self.up)
        self.assertEqual(result.spare, -2)
        self.assertEqual(result.status, "LOW MARGIN")

    def test_strong_signal(self):
        result = budget.calculate(self.bench, self.down)
        self.assertEqual(result.headroom, D("-12.56"))
        self.assertEqual(result.status, "OVERLOAD")

    def test_exact_reserve(self):
        result = budget.calculate(self.large, self.up, reserve=D("1"))
        self.assertEqual(result.spare, 0)
        self.assertEqual(result.status, "PASS")

    def test_reject_negative_and_inverted_specs(self):
        for path in (dict(self.small, km="-1"), dict(self.small, split_min_db="25")):
            with self.subTest(path=path), self.assertRaises(ValueError):
                budget.calculate(path, self.up)
