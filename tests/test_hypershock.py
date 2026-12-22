import json
import math
import unittest

import numpy as np

import reactor
import surrogate
import sweep
from tools import preview


class ReactorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exp = reactor.Experiment()

    def test_postpulse_state(self):
        self.assertIsNone(self.exp.prepare(2, 1450, 1, 0))
        gas = self.exp.neutral
        density = gas.density
        self.assertEqual(gas.X[self.exp.radicals].sum(), 0)
        before = [gas.elemental_mass_fraction(x) for x in gas.element_names]
        self.assertGreater(self.exp.prepare(2, 1450, 1, 140), 0)
        after = [gas.elemental_mass_fraction(x) for x in gas.element_names]
        np.testing.assert_allclose(before, after, atol=1e-14)
        self.assertAlmostEqual(gas.density, density)
        self.assertAlmostEqual(gas.T, 1450)
        self.assertGreater(gas['O'].X[0], 0)
        self.assertGreater(gas['H'].X[0], 0)
        self.assertEqual(gas['OH'].X[0], 0)

    def test_new_run_matches_saved_cases(self):
        samples = dict(surrogate.rows(sweep.DATA / "grid.csv"))
        for field in (140, 0, 200):
            case = (2, 1450, 1, field)
            np.testing.assert_allclose(self.exp.run(*case)[:4], samples[case], rtol=2e-4)

    def test_no_ignition(self):
        self.assertEqual(self.exp.run(1, 500, 1, 0)[:4], (None,)*4)


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads(surrogate.MODEL.read_text())

    def test_offline_example_is_current(self):
        example = (preview.ROOT / "HyperShock.html").read_text(encoding="utf-8")
        self.assertTrue(example == preview.build(), "Regenerate the example with python tools/preview.py")

    def test_grid(self):
        samples = list(surrogate.rows(sweep.DATA / "grid.csv"))
        self.assertEqual(len(samples), math.prod(map(len, sweep.AXES)))
        self.assertEqual(self.model['axes'], sweep.AXES)
        predictions = [surrogate.predict(self.model, *x) for x, _ in samples]
        np.testing.assert_allclose(predictions, [y for _, y in samples], rtol=1e-12)

    def test_holdout(self):
        training = dict(surrogate.rows(sweep.DATA / "grid.csv"))
        holdout = dict(surrogate.rows(sweep.DATA / "holdout.csv"))
        self.assertTrue(training.keys().isdisjoint(holdout))
        self.assertEqual(len(holdout), 150)
        for x, y in holdout.items():
            np.testing.assert_allclose(surrogate.predict(self.model, *x), y, rtol=.01)

    def test_limits(self):
        for point in [(0, 1450, 1, 0), (2, 2000, 1, 140), (2, 1450, 1, 50),
                      (2, 1450, 1, 205), (2, 1450, float('nan'), 140)]:
            with self.assertRaises(ValueError):
                surrogate.predict(self.model, *point)


if __name__ == "__main__":
    unittest.main()
