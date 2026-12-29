from dataclasses import replace
import unittest

from genesis.lab_diagnostics import anchor_deaths, death_rows, recent_rates, reconcile
from genesis.lab_observer import Frame, clock
from genesis.neural import World


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.frame = Frame.read(World())

    def test_all_checks_report_without_repair(self):
        f = self.frame
        self.assertEqual(reconcile(f), [])
        food = tuple((i,0,0,i%3) for i in range(423))
        bad = replace(f, food=food, cells=dict.fromkeys(range(221)),
                      metrics=dict(f.metrics, deaths=10, death_causes={"age":11}))
        failures = reconcile(bad)
        self.assertEqual(len(failures), 7)
        self.assertIn("Living cells 221 · expected 88", failures)
        self.assertIn("Causes 11 · expected 10", failures)
        self.assertEqual(bad.metrics["deaths"], 10)

    def test_waiting_and_true_elapsed_rates(self):
        dt, rates = recent_rates(self.frame)
        self.assertEqual(dt, 0)
        self.assertTrue(all(r == (None,None) for r in rates.values()))
        m = self.frame.metrics
        f = replace(self.frame, tick=1201, samples=(m, dict(m, tick=20, births=3)),
                    metrics=dict(m, births=7, food=m["food"]-1))
        dt, rates = recent_rates(f)
        self.assertEqual(dt, 59.05)
        self.assertEqual(rates["births"], (4,4/dt))
        self.assertEqual(rates["food"], (-1,-1/dt))
        self.assertEqual(recent_rates(f)[1], rates)

    def test_event_time_newest_first_and_eviction(self):
        events = tuple((i//2,i,"age") for i in range(200))
        rows = death_rows(replace(self.frame, events=events))
        self.assertEqual([r[1] for r in rows[:2]], [199,198])
        self.assertEqual(clock(rows[0][0]), "00:04.95")
        shifted = ((100,200,"caught"),)+rows[:-1]
        self.assertEqual(anchor_deaths(rows, shifted, 0), (0, False))
        self.assertEqual(anchor_deaths(rows, shifted, 280), (324, False))
        self.assertTrue(anchor_deaths(rows, shifted, 44*199+188)[1])
