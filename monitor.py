"""Condition logic with hysteresis. Independent of MicroPython hardware APIs."""


def next_level(previous, value, warning, alert, warning_clear, alert_clear):
    # Enter at the upper threshold and leave only below the clear threshold.
    if value >= alert or (previous == 2 and value >= alert_clear):
        return 2
    if value >= warning or (previous >= 1 and value >= warning_clear):
        return 1
    return 0


class ConditionMonitor:
    def __init__(self):
        self.vibration_level = 0
        self.temperature_level = 0
        self.fault = False
        self.good_readings = 0

    def update(self, rms, temp):
        if (rms is None or temp is None or not 0 <= rms < float("inf")
                or not -40 <= temp <= 125):
            self.fault = True
            self.good_readings = 0
            return "FAULT"
        if self.fault:
            self.good_readings += 1
            if self.good_readings < 3:
                return "FAULT"
            self.fault = False
            self.vibration_level = 0
            self.temperature_level = 0
        self.vibration_level = next_level(
            self.vibration_level, rms, 0.06, 0.12, 0.05, 0.10)
        self.temperature_level = next_level(
            self.temperature_level, temp, 45, 60, 42, 57)
        level = max(self.vibration_level, self.temperature_level)
        return ("NORMAL", "WARNING", "ALERT")[level]
