"""Run with python tests/test_audio_faults.py. Only NumPy, SciPy and the included Ah are used."""
from pathlib import Path
import unittest

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from audio_faults import automation_check, compression, defects, knee_test, peak_correction, peak_location


class AudioChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rate, samples = wavfile.read(Path(__file__).resolve().parents[1]/"examples/input/ahh.wav")
        assert rate == 48000
        cls.x = .35*samples.astype(float)/np.max(abs(samples))

    def test_isolated_faults_and_controls(self):
        for rate in [44100, 48000, 96000]:
            x = resample_poly(self.x, rate, 48000)
            self.assertFalse(any(defects(x, x, rate).values()))
            wet = x.copy()
            amp = 10**(-45/20)
            wet[5000] += amp
            wet[10000:10120] += amp*.5*(1+np.cos(np.arange(120)*np.pi/120))
            wet[20000:20000+rate//1000] = 0
            found = defects(x, wet, rate)
            for i in [5000, 10000]:
                self.assertTrue(any(abs(n-i) < 10 for n in found["click"]), (rate, i, found))
            self.assertTrue(any(abs(n-20000) < 10 for n in found["dropout"]))

    def test_limiter_and_simultaneous_click(self):
        pre = self.x*3
        y = pre+peak_correction(self.x, pre)
        stats, correction = knee_test(self.x, y, pre, 48000)
        self.assertGreater(stats["knee_samples"], 0)
        self.assertLess(stats["fold4_db"], stats["fold_db"])
        i = np.argmax(abs(correction))
        y[i] += .02
        self.assertTrue(any(abs(t-i)<5 for t in defects(self.x, y, 48000, correction)["click"]))
        with self.assertRaises(ValueError):
            knee_test(self.x, y, pre, 48000)

    def test_subrail_clipping(self):
        y = np.clip(self.x, -.14, .14)
        flags = defects(self.x, y, 48000)
        self.assertTrue(flags["plateau"])
        self.assertFalse(flags["overload"])
        self.assertLess(peak_location(y)[0], 0)

    def test_inter_sample_peak(self):
        x = np.zeros(4800)
        x[100] = .99
        x[2000:2002] = .94
        peak, at = peak_location(x)
        self.assertGreater(peak, 0)
        self.assertIn(at, [2000, 2001])

    def test_pause(self):
        x = self.x.copy()
        x[20000:30000] = 0
        wet = x.copy()
        wet[20001] = .005
        wet[25000] = .01
        flags = defects(x, wet, 48000)
        self.assertEqual(flags["tail"], [20001])
        self.assertEqual(flags["pause"], [25000])

    def test_saturation_and_automation(self):
        self.assertAlmostEqual(compression(self.x, self.x*.4)["drop"], 0)
        self.assertLess(compression(self.x, .1*np.tanh(self.x/.1))["drop"], -3)
        y = self.x.copy()
        y[24000:] += .012
        self.assertEqual(automation_check(self.x, y, [24000], 48000)["points"], [24000])

    def test_invalid(self):
        for y in [self.x[:-1], self.x*np.nan]:
            with self.assertRaises(ValueError):
                defects(self.x, y, 48000)


if __name__ == "__main__":
    unittest.main()
