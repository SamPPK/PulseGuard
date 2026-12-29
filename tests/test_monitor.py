import math
import unittest
from monitor import ConditionMonitor, next_level


class ThresholdTests(unittest.TestCase):
    def test_entry_boundaries(self):
        for value, expected in [(0.059, "NORMAL"), (0.06, "WARNING"),
                                (0.119, "WARNING"), (0.12, "ALERT")]:
            with self.subTest(value=value):
                self.assertEqual(ConditionMonitor().update(value, 24), expected)
        for value, expected in [(44.9, "NORMAL"), (45, "WARNING"),
                                (59.9, "WARNING"), (60, "ALERT")]:
            with self.subTest(value=value):
                self.assertEqual(ConditionMonitor().update(0.01, value), expected)

    def test_vibration_clear_boundaries(self):
        m = ConditionMonitor()
        values = [0.06, 0.05, 0.049, 0.12, 0.10, 0.099, 0.049]
        expected = ["WARNING", "WARNING", "NORMAL", "ALERT",
                    "ALERT", "WARNING", "NORMAL"]
        self.assertEqual([m.update(v, 24) for v in values], expected)

    def test_temperature_clear_boundaries(self):
        m = ConditionMonitor()
        values = [45, 42, 41.9, 60, 57, 56.9, 41.9]
        expected = ["WARNING", "WARNING", "NORMAL", "ALERT",
                    "ALERT", "WARNING", "NORMAL"]
        self.assertEqual([m.update(0.01, t) for t in values], expected)

    def test_direct_jump_and_clear(self):
        m = ConditionMonitor()
        self.assertEqual(m.update(0.2, 24), "ALERT")
        self.assertEqual(m.update(0.01, 24), "NORMAL")

    def test_channels_keep_independent_history(self):
        m = ConditionMonitor()
        self.assertEqual(m.update(0.13, 46), "ALERT")
        self.assertEqual(m.update(0.01, 43), "WARNING")
        self.assertEqual(m.update(0.055, 41), "NORMAL")
        self.assertEqual(m.update(0.01, 61), "ALERT")
        self.assertEqual(m.update(0.07, 58), "ALERT")
        self.assertEqual(m.update(0.07, 56), "WARNING")

    def test_hysteresis_helper(self):
        self.assertEqual(next_level(0, 0.055, .06, .12, .05, .10), 0)
        self.assertEqual(next_level(1, 0.055, .06, .12, .05, .10), 1)
        self.assertEqual(next_level(2, 0.105, .06, .12, .05, .10), 2)


class FaultTests(unittest.TestCase):
    def test_invalid_readings(self):
        for rms, temp in [(None, 24), (.01, None), (-1, 24),
                          (math.nan, 24), (math.inf, 24),
                          (.01, math.nan), (.01, math.inf),
                          (.01, -41), (.01, 126)]:
            with self.subTest(rms=rms, temp=temp):
                self.assertEqual(ConditionMonitor().update(rms, temp), "FAULT")

    def test_valid_temperature_limits(self):
        for temp in [-40, 125]:
            with self.subTest(temp=temp):
                self.assertNotEqual(ConditionMonitor().update(.01, temp), "FAULT")

    def test_recovery_requires_three_valid_readings(self):
        m = ConditionMonitor()
        self.assertEqual(m.update(.01, None), "FAULT")
        self.assertEqual(m.update(.01, 24), "FAULT")
        self.assertEqual(m.update(.01, 24), "FAULT")
        self.assertEqual(m.update(.01, 24), "NORMAL")

    def test_new_fault_restarts_recovery(self):
        m = ConditionMonitor()
        for temp in [None, 24, 24, None, 24, 24]:
            self.assertEqual(m.update(.01, temp), "FAULT")
        self.assertEqual(m.update(.01, 24), "NORMAL")

    def test_recovery_uses_current_conditions(self):
        m = ConditionMonitor()
        self.assertEqual(m.update(.13, 24), "ALERT")
        self.assertEqual(m.update(.01, None), "FAULT")
        self.assertEqual(m.update(.01, 61), "FAULT")
        self.assertEqual(m.update(.01, 61), "FAULT")
        self.assertEqual(m.update(.01, 61), "ALERT")


if __name__ == "__main__":
    unittest.main()
