"""Tests for the window and comparison maths. No network needed.

    python -m unittest -v test_air
"""

import unittest

from air import CITIES, cleanest_window, comparison, mean, resolve_location, worst_hour


def rows(values, key="pm2_5"):
    return [{"time": "2026-12-20T{:02d}:00".format(i), key: v} for i, v in enumerate(values)]


class MeanTests(unittest.TestCase):
    def test_average(self):
        self.assertAlmostEqual(mean([10, 20, 30]), 20)

    def test_empty_is_zero(self):
        self.assertAlmostEqual(mean([]), 0.0)


class WindowTests(unittest.TestCase):
    def test_finds_the_lowest_block(self):
        start, value = cleanest_window(rows([50, 40, 10, 5, 5, 5, 60]), 3)
        self.assertEqual(start, "2026-12-20T03:00")
        self.assertAlmostEqual(value, 5.0)

    def test_ties_go_to_the_earliest(self):
        start, _ = cleanest_window(rows([1, 1, 1, 1]), 3)
        self.assertEqual(start, "2026-12-20T00:00")

    def test_too_few_hours_returns_nothing(self):
        start, value = cleanest_window(rows([5, 6]), 3)
        self.assertIsNone(start)
        self.assertAlmostEqual(value, 0.0)

    def test_zero_window_is_rejected(self):
        with self.assertRaises(ValueError):
            cleanest_window(rows([5, 6]), 0)


class WorstTests(unittest.TestCase):
    def test_finds_the_highest_hour(self):
        time, value = worst_hour(rows([5, 90, 7]))
        self.assertEqual(time, "2026-12-20T01:00")
        self.assertAlmostEqual(value, 90)

    def test_empty_series(self):
        self.assertEqual(worst_hour([]), (None, 0.0))


class ComparisonTests(unittest.TestCase):
    def test_above_the_baseline(self):
        self.assertAlmostEqual(comparison(120, 100), 20.0)

    def test_below_the_baseline(self):
        self.assertAlmostEqual(comparison(80, 100), -20.0)

    def test_zero_baseline_has_no_percentage(self):
        self.assertIsNone(comparison(80, 0))


class LocationTests(unittest.TestCase):
    def test_the_whole_country_is_there(self):
        self.assertEqual(len(CITIES), 27)

    def test_known_city_is_case_insensitive(self):
        lat, lon, name = resolve_location("Fayoum", None, None)
        self.assertEqual(name, "fayoum")
        self.assertAlmostEqual(lat, 29.31)

    def test_coordinates_win_over_the_city(self):
        lat, lon, name = resolve_location("cairo", 24.09, 32.90)
        self.assertIsNone(name)
        self.assertAlmostEqual(lat, 24.09)

    def test_half_a_coordinate_is_rejected(self):
        with self.assertRaises(SystemExit):
            resolve_location("cairo", 30.0, None)

    def test_unknown_city_is_rejected(self):
        with self.assertRaises(SystemExit):
            resolve_location("atlantis", None, None)


if __name__ == "__main__":
    unittest.main()
