import unittest

from genesis.lab_recipe import Draft, FIELDS, STRATEGIES
from genesis.neural import Recipe


class DraftTests(unittest.TestCase):
    def test_all_seven_fields_bounds_and_schema(self):
        active = Recipe()
        for key, (_, low, high) in FIELDS.items():
            with self.subTest(key=key):
                draft = Draft.from_recipe(active)
                for value in (low, high):
                    draft.set_value(key, value)
                    self.assertEqual(float(value), getattr(draft.validate(), key))
                for bad in ("-1", "4294967296", "", "false", "1,000", "NaN", "1e-1", "∞", "４２"):
                    draft.set_value(key, bad)
                    self.assertIn(key, draft.errors(review=True))
                    with self.assertRaises(ValueError):
                        draft.validate()
                with self.assertRaises(ValueError):
                    draft.set_value(key, True)
        for strategy in STRATEGIES:
            draft.set_value("strategy", strategy)
            self.assertTrue(draft.valid("strategy"))
        draft.set_value("strategy", "other")
        self.assertEqual(draft.errors()["strategy"], "! Choose one founder strategy.")
        draft = Draft.from_recipe(active)
        draft.values["extra"] = "1"
        with self.assertRaises(ValueError):
            draft.validate()

    def test_decimal_round_trip_clamp_and_no_typed_clamp(self):
        active = Recipe(mutation=.12345678912345678)
        draft = Draft.from_recipe(active)
        self.assertEqual(draft.values["pressure"], "1.00")
        self.assertEqual(draft.validate(), active)
        draft.set_value("predators", " +0 ")
        self.assertEqual(draft.diff(active), {"predators": (8, 0)})
        draft.set_value("mutation", "0.0299")
        draft.nudge("mutation", 1)
        self.assertEqual(draft.values["mutation"], "0.0399")
        draft.nudge("mutation", -1)
        draft.nudge("mutation", -1)
        self.assertEqual(draft.values["mutation"], "0.02")
        draft.set_value("mutation", "0.3000000000000000000000001")
        self.assertFalse(draft.valid("mutation"))
        draft.nudge("mutation", -1)
        self.assertEqual(draft.values["mutation"], "0.3000000000000000000000001")
        draft.set_value("mutation", "+.21")
        self.assertEqual(draft.validate().mutation, .21)
        draft.set_value("seed", "42.0")
        self.assertFalse(draft.valid("seed"))
        self.assertEqual(active, Recipe(mutation=.12345678912345678))

    def test_wrap_limit_and_transient_blank(self):
        draft = Draft.from_recipe(Recipe(seed=2**32-1))
        draft.increment_seed()
        self.assertEqual(draft.validate().seed, 0)
        draft.set_value("seed", "")
        self.assertFalse(draft.errors())
        self.assertIn("seed", draft.errors(review=True))
        draft.blurred.add("seed")
        self.assertIn("seed", draft.errors())
        draft.increment_seed()
        self.assertEqual(draft.values["seed"], "")
        with self.assertRaises(ValueError):
            draft.set_value("seed", "1"*33)
