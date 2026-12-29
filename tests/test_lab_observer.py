from dataclasses import replace
from math import pi
import unittest

from genesis.lab_family import FamilyIndex
from genesis.lab_field import PoseBuffer
from genesis.lab_observer import RunView, clock, metric, number
from genesis.neural import Recipe, World


class ObserverTests(unittest.TestCase):
    def setUp(self):
        self.world = World(Recipe(prey=20, predators=0))
        self.run = RunView.capture(self.world)

    def test_detached_current_and_founders_and_missing_conventions(self):
        world, run = self.world, self.run
        old = run.frame
        self.assertIsNot(old.cells[1], world.cells[1])
        self.assertIs(old.cells[1].genome, world.cells[1].genome)
        self.assertIsNot(old.metrics["death_causes"], world.samples[0]["death_causes"])
        world.step()
        state = world.digest(), world.rng.getstate()
        run.on_step(world)
        self.assertEqual((world.digest(), world.rng.getstate()), state)
        self.assertEqual(old.cells[1].age, 0)
        self.assertEqual(run.at_tick(1), world.metrics())
        self.assertIsNone(run.at_tick(2))
        empty = dict(old.metrics, prey=0, distinct_brains=0)
        self.assertEqual(metric(empty, "generation"), "—")
        self.assertEqual(metric(empty, "mean_grouping"), "—")
        self.assertEqual(metric(empty, "distinct_brains"), "0")
        self.assertEqual(metric(old.metrics, "generation"), "0")
        self.assertEqual(number(-.0001, 2), "0.00")
        self.assertEqual(number(-2345.5, 2, signed=True), "−2,345.50")
        self.assertEqual(clock(1), "00:00.05")
        self.assertEqual(clock(72000), "1:00:00.00")
        self.assertEqual(clock(1728001), "1d 00:00:00")
        self.assertEqual(clock(1728001, True), "1d 00:00:00.05")

    def test_retained_death_without_false_cause_or_reverse_links(self):
        run = self.run
        run.select(1)
        before = run.frame
        c = before.cells[1]
        child = c._replace(id=21, parent=1, generation=1)
        frame = replace(before, tick=1, cells={2: before.cells[2], 21: child},
                        events=((0,1,"caught"), (0,22,"starved")))
        family = run.family
        new, lost = family.observe(frame)
        self.assertEqual(new, {21})
        self.assertIn(1, lost)
        self.assertNotIn(22, family.records)
        self.assertIsNone(family.records[3].cause)
        self.assertEqual((family.records[1].event, family.records[1].cause), (0,"caught"))
        self.assertEqual(family.children(1), [21])
        self.assertEqual(family.ancestry(21), [1,21])
        self.assertEqual(family.deltas(21), (0,)*5)
        family.limit = 20
        family.prune()
        self.assertEqual(family.evictions, 1)
        self.assertNotIn(1, family.records)
        self.assertFalse(family.children(1))
        self.assertEqual(family.ancestry(21), [1,21])
        self.assertEqual(family.deltas(21), (None,)*5)
        self.assertEqual(run.subject.cause, "caught")

    def test_branched_children_and_birth_traits(self):
        c = self.run.frame.cells[1]
        frame = replace(self.run.frame, cells={1: c})
        family = FamilyIndex.seed(frame)
        first = c._replace(id=30, parent=1, generation=1, genome=replace(c.genome, speed=c.genome.speed+.0051))
        second = c._replace(id=25, parent=1, generation=1)
        family.observe(replace(frame, tick=1, cells={30:first, 1:c, 25:second}))
        self.assertEqual(family.children(1), [25,30])
        self.assertEqual(family.ancestry(30), [1,30])
        self.assertAlmostEqual(family.deltas(30)[0], .0051)
        self.assertEqual(family.records[1].generation, 0)
        self.assertEqual(family.deltas(1), (None,)*5)

    def test_short_arc_newborn_first_pose_ripple_limit_and_gap(self):
        frame = self.run.frame
        old = frame.cells[1]._replace(heading=pi-.1)
        poses = PoseBuffer(replace(frame, cells={1:old}))
        children = {i: old._replace(id=i, x=i, parent=1) for i in range(2, 52)}
        now = old._replace(heading=-pi+.1)
        poses.observe(replace(frame, tick=1, cells={1:now, **children}), True, 150)
        self.assertAlmostEqual(dict(poses.interpolate(.5))[1][2], pi)
        self.assertEqual(dict(poses.interpolate(.1))[51][0], 51)
        rings = list(poses.ripple_batch(200))
        self.assertEqual(len(rings), 48)
        self.assertEqual(rings[0][0:3:2], (4, 10.5))
        self.assertFalse(list(poses.ripple_batch(390)))
        poses.observe(replace(frame, tick=4), True, 400)
        self.assertFalse(poses.rings)
        self.assertEqual(set(dict(poses.interpolate(0))), set(frame.cells))
