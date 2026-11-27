import datetime
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from shutdown_timer import settings, timer_core  # noqa: E402


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class CountdownTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.timer = timer_core.Countdown(3 * 3600 + 2 * 60, clock=self.clock)

    def test_counts_down(self):
        self.clock.now += 60
        self.assertEqual(self.timer.remaining_seconds(), 3 * 3600 + 60)
        self.assertFalse(self.timer.finished())

    def test_rounds_up_partial_seconds(self):
        self.clock.now += 0.4
        self.assertEqual(self.timer.remaining_seconds(), 3 * 3600 + 2 * 60)

    def test_finishes(self):
        self.clock.now += 3 * 3600 + 2 * 60
        self.assertTrue(self.timer.finished())
        self.assertEqual(self.timer.remaining_seconds(), 0)

    def test_pause_keeps_the_time(self):
        self.clock.now += 100
        self.timer.pause()
        self.clock.now += 5000
        self.assertEqual(self.timer.remaining_seconds(), 10920 - 100)
        self.timer.resume()
        self.clock.now += 20
        self.assertEqual(self.timer.remaining_seconds(), 10920 - 120)

    def test_add_time_running_and_paused(self):
        self.timer.add(15 * 60)
        self.assertEqual(self.timer.remaining_seconds(), 10920 + 900)
        self.timer.pause()
        self.timer.add(3600)
        self.assertEqual(self.timer.remaining_seconds(), 10920 + 900 + 3600)

    def test_reset_and_replace(self):
        self.clock.now += 500
        self.timer.reset()
        self.assertEqual(self.timer.remaining_seconds(), 10920)
        self.timer.replace(600)
        self.clock.now += 100
        self.assertEqual(self.timer.remaining_seconds(), 500)
        self.timer.reset()
        self.assertEqual(self.timer.remaining_seconds(), 600)

    def test_rejects_zero(self):
        with self.assertRaises(ValueError):
            timer_core.Countdown(0)


class HelpersTest(unittest.TestCase):
    def test_seconds_until_today_and_tomorrow(self):
        now = datetime.datetime(2026, 11, 27, 22, 0, 30)
        self.assertEqual(timer_core.seconds_until(23, 30, now), 89 * 60 + 30)
        self.assertEqual(timer_core.seconds_until(7, 0, now), 8 * 3600 + 59 * 60 + 30)
        self.assertEqual(timer_core.seconds_until(22, 0, now), 24 * 3600 - 30)

    def test_format_and_parse(self):
        self.assertEqual(timer_core.format_hms(3 * 3600 + 2 * 60 + 5), "03:02:05")
        self.assertEqual(timer_core.format_hms(-4), "00:00:00")
        self.assertEqual(timer_core.parse_hms("3:02"), 3 * 3600 + 120)
        self.assertEqual(timer_core.parse_hms("01:00:30"), 3630)
        self.assertEqual(timer_core.parse_hms("90"), 5400)
        for bad in ("", "abc", "1:75", "0", "1:2:3:4", "-5"):
            self.assertIsNone(timer_core.parse_hms(bad), bad)

    def test_stage_colors(self):
        self.assertEqual(timer_core.stage(31 * 60), "green")
        self.assertEqual(timer_core.stage(30 * 60), "yellow")
        self.assertEqual(timer_core.stage(10 * 60), "orange")
        self.assertEqual(timer_core.stage(60), "red")
        self.assertEqual(timer_core.stage(59), "black")

    def test_crossed_marks(self):
        self.assertEqual(timer_core.crossed_marks(3601, 3599), [3600])
        self.assertEqual(timer_core.crossed_marks(301, 300), [300])
        self.assertEqual(timer_core.crossed_marks(3000, 2000), [])
        self.assertEqual(timer_core.crossed_marks(7300, 20), [7200, 3600, 1800, 300, 30])


class SettingsTest(unittest.TestCase):
    def test_round_trip_and_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "sub", "settings.json")
            self.assertEqual(settings.load(path), settings.Settings())
            settings.save(settings.Settings(action="suspend", hours=3, minutes=2, use_password=True), path)
            loaded = settings.load(path)
            self.assertEqual((loaded.action, loaded.hours, loaded.minutes, loaded.use_password),
                             ("suspend", 3, 2, True))

    def test_bad_values_are_cleaned(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "settings.json")
            with open(path, "w") as f:
                f.write('{"action": "explode", "mode": "time_of_day", "hours": 40, "minutes": -3, "extra": 1}')
            loaded = settings.load(path)
            self.assertEqual((loaded.action, loaded.hours, loaded.minutes), ("poweroff", 23, 0))
            with open(path, "w") as f:
                f.write("not json")
            self.assertEqual(settings.load(path), settings.Settings())


if __name__ == "__main__":
    unittest.main()
