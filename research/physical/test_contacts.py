"""Offline regression and listening-set checks for the two contact modes."""

from prepare_inputs import AH
import unittest
import numpy as np
import parselmouth
import soundfile as sf
from contact_motion import render_contacts, ContactSettings


class ContactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x, fs = sf.read(AH)
        assert fs == 48000
        cls.audio, cls.tr, cls.c = render_contacts(cls.x)

    def test_silence_and_finiteness(self):
        for x in [np.zeros(24001), self.x]:
            y, _, _ = render_contacts(x)
            for k, signal in y.items():
                self.assertEqual(len(x), len(signal))
                self.assertTrue(np.all(np.isfinite(signal)))
                np.testing.assert_array_equal(
                    signal, x if not np.any(x) else self.audio[k]
                )

    def test_independent_lanes(self):
        y, _, _ = render_contacts(self.x, ContactSettings(creak=0))
        np.testing.assert_array_equal(y["creak"], self.x)
        np.testing.assert_array_equal(y["rattle"], self.audio["rattle"])
        y, _, _ = render_contacts(self.x, ContactSettings(rattle=0))
        np.testing.assert_array_equal(y["rattle"], self.x)
        np.testing.assert_array_equal(y["creak"], self.audio["creak"])

    def test_automation(self):
        y, tr, _ = render_contacts(
            self.x,
            ContactSettings(
                automation=((0, 1, 0), (0.5, 1, 0), (0.75, 0, 0.75), (1.4, 0, 0.75))
            ),
        )
        np.testing.assert_array_equal(y["rattle"][36000:], self.x[36000:])
        np.testing.assert_array_equal(y["creak"][:24000], self.x[:24000])
        np.testing.assert_allclose(
            y["creak"][36000:],
            0.75 * self.audio["creak"][36000:] + 0.25 * self.x[36000:],
            atol=2e-15,
        )
        np.testing.assert_array_equal(tr["focus"], self.tr["focus"])

    def test_unvoiced_gap(self):
        x = np.r_[self.x[:24000], np.zeros(24000), self.x[24000:48000]]
        y, tr, _ = render_contacts(x)
        for signal in y.values():
            np.testing.assert_array_equal(signal[28400:43300], x[28400:43300])

    def test_contact_and_release(self):
        tr = self.tr
        self.assertGreaterEqual(tr["opening"].min(), 0.06)
        self.assertTrue(np.all((tr["contact"] >= 0) & (tr["contact"] <= 1)))
        self.assertFalse(np.any((tr["hit"] > 0) & (tr["release"] > 0)))
        self.assertGreater(np.std(tr["rate"]), 2)
        self.assertGreater(np.std(tr["rate"] - tr["other_rate"]), 3)
        idx = np.flatnonzero(np.diff((tr["contact"] > 0.25).astype(int)) == 1)
        self.assertGreater(len(idx), 45)
        self.assertGreater(np.std(np.diff(idx)) / np.mean(np.diff(idx)), 0.12)

    def test_compensated_groups(self):
        c = self.c
        starts = np.flatnonzero(np.r_[True, np.diff(c["group"]) != 0])
        np.testing.assert_array_equal(c["shift"][starts], 0)
        self.assertGreaterEqual(len(np.unique(np.diff(starts))), 4)
        self.assertTrue(np.any(c["shift"] > 0))
        self.assertTrue(np.any(c["shift"] < 0))
        self.assertTrue(np.any(c["catch_depth"] > 0))
        self.assertLessEqual(np.max(abs(c["shift"])), 0.00045 * 24000)

    def test_ah_pitch_and_difference(self):
        def pitch(x):
            return (
                parselmouth.Sound(x, 48000)
                .to_pitch_ac(0.005, 68, pitch_ceiling=820)
                .selected_array
            )

        dry = pitch(self.x)
        idx = (dry["frequency"] > 0) & (dry["strength"] > 0.7)
        for k, y in self.audio.items():
            f = pitch(y)["frequency"]
            deviation = 1200 * np.log2(np.maximum(10, f[idx]) / dry["frequency"][idx])
            self.assertGreater(np.mean(abs(deviation) < 50), 0.98)
            # A silent or trivially attenuated effect must not pass the pitch test.
            projection = self.x * np.dot(self.x, y) / np.dot(self.x, self.x)
            self.assertGreater(
                np.linalg.norm(y - projection) / np.linalg.norm(self.x), 0.08
            )
        a, b = [self.audio[k] - self.x for k in ["creak", "rattle"]]
        self.assertLess(abs(np.corrcoef(a, b)[0, 1]), 0.6)

    def test_bad_values(self):
        for bad in [np.full(24000, np.inf), np.zeros((48000, 2)), np.zeros(23000)]:
            with self.assertRaises(ValueError):
                render_contacts(bad)
        for p in [
            ContactSettings(creak=-1),
            ContactSettings(rattle=1.5),
            ContactSettings(automation=((0.6, 1, 1), (0.2, 1, 0))),
            ContactSettings(automation=((0.6, 0, np.nan),)),
        ]:
            with self.assertRaises(ValueError):
                render_contacts(self.x, p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
