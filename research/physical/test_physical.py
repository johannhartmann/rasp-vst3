"""Small offline regression tests. No network or plug-in host required."""

from prepare_inputs import AH
import unittest
import numpy as np
import soundfile as sf
from physical_motion import FS, Parameters, render, coupled_phase


class PhysicalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        x, fs = sf.read(AH)
        assert fs == 48000
        cls.x = x[4500:66111]
        cls.out, cls.trace, cls.metrics = render(cls.x)

    def test_silence(self):
        z = np.zeros(28801)
        out, tr, m = render(z)
        for y in out.values():
            np.testing.assert_array_equal(y, z)

    def test_bypass(self):
        out, tr, m = render(self.x, Parameters(intensity=0))
        for y in out.values():
            np.testing.assert_array_equal(y, self.x)

    def test_bounds_and_repeatability(self):
        out, tr, m = render(self.x)
        self.assertGreater(m["min_transmission"], 0)
        self.assertGreater(m["max_filter_delta"], 0.001)
        for k, y in out.items():
            self.assertTrue(np.all(np.isfinite(y)))
            self.assertEqual(y.shape, self.x.shape)
            np.testing.assert_array_equal(y, self.out[k])
            self.assertGreater(np.std(y - self.x), 0.008 * np.std(self.x))
        for k, j in [
            ("locked", "tract"),
            ("locked", "free_run"),
            ("locked", "aperture"),
        ]:
            self.assertGreater(np.std(out[k] - out[j]), 0.002 * np.std(self.x))

    def test_stop_tract(self):
        out, tr, m = render(self.x, Parameters(tract=0))
        np.testing.assert_array_equal(out["locked"], out["tract"])
        np.testing.assert_array_equal(out["locked"], self.out["locked"])

    def test_stop_coupling(self):
        out, tr, m = render(self.x, Parameters(lock_hz=0))
        np.testing.assert_allclose(out["locked"], out["free_run"], rtol=0, atol=2e-8)
        np.testing.assert_array_equal(out["aperture"], self.out["aperture"])
        np.testing.assert_array_equal(out["new_rasp"], self.out["new_rasp"])
        np.testing.assert_array_equal(tr["rate"], tr["free"])

    def test_glide(self):
        # Only a pitch control trajectory. No test audio synthesized.
        t = np.arange(3 * FS) / FS
        f = np.interp(t, [0, 1, 2, 3], [156, 156, 233, 233])
        stable = np.where((t > 1) & (t < 2), 0.08, 1.0)
        phi, (n, rate, free) = coupled_phase(
            f,
            np.cumsum(f) / FS,
            np.ones_like(t),
            stable,
            np.zeros_like(t),
            Parameters(free_hz=71),
        )
        self.assertTrue(np.all(np.diff(phi) > 0))
        self.assertTrue(np.max(np.diff(phi)) < 0.005)
        self.assertEqual(n[500], 2)
        self.assertEqual(n[-500], 3)
        self.assertAlmostEqual(rate[1000], 78, places=1)
        self.assertAlmostEqual(rate[-500], 233 / 3, places=1)
        self.assertLess(float(np.max(abs(rate[2200:3700] - free[2200:3700]))), 0.45)

    def test_gate(self):
        z = np.r_[self.x[:23040], np.zeros(24000), self.x[23040:46080]]
        out, tr, m = render(z)
        for y in out.values():
            np.testing.assert_array_equal(y[28000:42000], np.zeros(14000))

    def test_independent_controls(self):
        for lane, key, other in [
            ("rasp", "new_rasp", "new_growl"),
            ("growl", "new_growl", "new_rasp"),
        ]:
            out, tr, _ = render(self.x, Parameters(**{lane: 0}))
            np.testing.assert_array_equal(out[key], self.x)
            np.testing.assert_array_equal(out[other], self.out[other])
            np.testing.assert_array_equal(tr["gate"], self.trace["gate"])
        muted, tr, _ = render(self.x, Parameters(rasp=0, growl=0))
        for key in ["tract", "locked", "gated", "free_run"]:
            np.testing.assert_array_equal(muted[key], self.x)

    def test_automation_and_early_release(self):
        out, tr, _ = render(
            self.x,
            Parameters(automation=((0, 1, 1, 1), (0.34, 1, 1, 1), (0.52, 0, 1, 1))),
        )
        np.testing.assert_array_equal(tr["gate"], self.trace["gate"])
        self.assertGreater(np.mean(tr["gate"][1300:]), 0.7)
        for key in ["new_growl", "new_rasp", "tract"]:
            np.testing.assert_array_equal(out[key][26000:], self.x[26000:])
        self.assertGreater(np.std(out["gated"][26000:] - self.x[26000:]), 1e-4)
        self.assertGreater(np.std(self.out["tract"] - self.out["gated"]), 1e-4)
        for curve in [((0, 0, 1, 1), (0, 1, 0, 1)), ((0, 0, 0, 3),), ((0, 1, 1),)]:
            with self.assertRaises(ValueError):
                render(self.x, Parameters(automation=curve))

    def test_shape_controls(self):
        for key in ["attenuate", "harmonics"]:
            self.assertGreater(np.std(self.out[key] - self.out["aperture"]), 1e-5)

    def test_input(self):
        for x in (self.x[:20], np.zeros((48000, 2)), np.full(48000, np.nan)):
            with self.assertRaises(ValueError):
                render(x)


if __name__ == "__main__":
    unittest.main(verbosity=2)
