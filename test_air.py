"""Tests for the window maths, the rules and the Arabic line. No network needed.

    python -m unittest -v test_air
"""

import unittest

import air
from air import (
    CITIES,
    max_known,
    mean_known,
    air_ok,
    ar_clock,
    ar_number,
    best_block,
    cleanest_window,
    comparison,
    mean,
    recommend,
    resolve_location,
    sun_ok,
    window_phrase,
    worst_hour,
)


def rows(values, key="pm2_5"):
    return [{"time": "2026-12-20T{:02d}:00".format(i), key: v} for i, v in enumerate(values)]


def hour_rows(pm25, *, uv=0.0, pm10=0.0, start_hour=0):
    """Hourly rows with the weather fields the rules read."""
    result = []
    for index, value in enumerate(pm25):
        if isinstance(uv, list):
            uv_value = uv[index]
        else:
            uv_value = uv
        result.append(
            {
                "time": "2026-12-20T{:02d}:00".format(start_hour + index),
                "pm2_5": value,
                "pm10": pm10,
                "dust": 0.0,
                "temperature": 20.0,
                "uv": uv_value,
            }
        )
    return result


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
        self.assertIsNone(value)

    def test_zero_window_is_rejected(self):
        with self.assertRaises(ValueError):
            cleanest_window(rows([5, 6]), 0)


class WorstTests(unittest.TestCase):
    def test_finds_the_highest_hour(self):
        time, value = worst_hour(rows([5, 90, 7]))
        self.assertEqual(time, "2026-12-20T01:00")
        self.assertAlmostEqual(value, 90)

    def test_empty_series(self):
        self.assertEqual(worst_hour([]), (None, None))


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


class AirRuleTests(unittest.TestCase):
    def test_under_both_limits_is_fine(self):
        self.assertTrue(air_ok({"pm2_5": 10.0, "pm10": 30.0}, 25.0, 50.0))

    def test_exactly_on_the_limit_is_fine(self):
        self.assertTrue(air_ok({"pm2_5": 25.0, "pm10": 50.0}, 25.0, 50.0))

    def test_either_particle_over_its_limit_is_not(self):
        self.assertFalse(air_ok({"pm2_5": 25.1, "pm10": 10.0}, 25.0, 50.0))
        self.assertFalse(air_ok({"pm2_5": 10.0, "pm10": 50.1}, 25.0, 50.0))

    def test_the_limit_comes_from_the_caller(self):
        self.assertFalse(air_ok({"pm2_5": 10.0, "pm10": 30.0}, 5.0, 50.0))


class SunRuleTests(unittest.TestCase):
    def test_mild_sun_passes(self):
        self.assertTrue(sun_ok({"uv": 3.0}, 5.0))

    def test_on_the_limit_passes(self):
        self.assertTrue(sun_ok({"uv": 5.0}, 5.0))

    def test_harsh_sun_fails(self):
        self.assertFalse(sun_ok({"uv": 5.1}, 5.0))

    def test_no_reading_is_not_clean_sun(self):
        self.assertFalse(sun_ok({"uv": None}, 5.0))


class BestBlockTests(unittest.TestCase):
    def test_takes_the_cleanest_fit_run(self):
        start, end = best_block(hour_rows([30, 30, 8, 9, 30]), 2, 25.0, 50.0, 5.0)
        self.assertEqual((start, end), (2, 4))

    def test_cuts_the_run_at_the_length(self):
        start, end = best_block(hour_rows([8, 8, 8, 8]), 2, 25.0, 50.0, 5.0)
        self.assertEqual((start, end), (0, 2))

    def test_a_run_can_be_shorter_than_the_length(self):
        start, end = best_block(hour_rows([30, 8, 30]), 3, 25.0, 50.0, 5.0)
        self.assertEqual((start, end), (1, 2))

    def test_harsh_sun_breaks_the_run(self):
        start, end = best_block(hour_rows([8, 8, 8], uv=[1.0, 9.0, 1.0]), 3, 25.0, 50.0, 5.0)
        self.assertEqual((start, end), (0, 1))

    def test_nothing_fit_returns_nothing(self):
        start, end = best_block(hour_rows([80, 90]), 3, 25.0, 50.0, 5.0)
        self.assertEqual((start, end), (None, None))

    def test_dirty_pm10_alone_blocks_the_block(self):
        start, end = best_block(hour_rows([5, 5], pm10=200.0), 2, 25.0, 50.0, 5.0)
        self.assertEqual((start, end), (None, None))


class ArabicTests(unittest.TestCase):
    def test_digits(self):
        self.assertEqual(ar_number(25), "\u0662\u0665")
        self.assertEqual(ar_number(6), "\u0666")

    def test_morning(self):
        self.assertEqual(ar_clock(6), ("\u0666", "الصبح"))

    def test_noon(self):
        self.assertEqual(ar_clock(12), ("\u0661\u0662", "الضهر"))

    def test_afternoon(self):
        self.assertEqual(ar_clock(16), ("\u0664", "بعد الضهر"))

    def test_evening(self):
        self.assertEqual(ar_clock(21), ("\u0669", "بالليل"))

    def test_same_part_of_day(self):
        self.assertEqual(window_phrase(16, 18), "من \u0664 لـ\u0666 بعد الضهر")

    def test_across_parts_of_day(self):
        self.assertEqual(
            window_phrase(11, 13),
            "من \u0661\u0661 الصبح لـ\u0661 بعد الضهر",
        )

    def test_one_hour(self):
        self.assertEqual(window_phrase(16, 16), "الساعة \u0664 بعد الضهر")


class RecommendTests(unittest.TestCase):
    def test_clean_air_and_mild_sun_opens_the_window(self):
        verdict = recommend(hour_rows([8, 8, 8, 8], uv=4.0, start_hour=16), 2, 25.0, 50.0, 5.0)
        self.assertEqual(verdict["action"], "open")
        self.assertIn("أيوه", verdict["line"])
        self.assertIn("الهوا نضيف", verdict["line"])
        self.assertIn("الشمس معتدلة", verdict["line"])
        self.assertIn("من \u0664 لـ\u0665 بعد الضهر", verdict["line"])

    def test_a_night_window_does_not_mention_the_sun(self):
        verdict = recommend(hour_rows([8, 8, 8], uv=0.0, start_hour=21), 2, 25.0, 50.0, 5.0)
        self.assertEqual(verdict["action"], "open")
        self.assertNotIn("الشمس", verdict["line"])
        self.assertIn("من \u0669 لـ\u0661\u0660 بالليل", verdict["line"])

    def test_dirty_air_all_day_says_no(self):
        verdict = recommend(hour_rows([80, 90, 70], uv=1.0), 2, 25.0, 50.0, 5.0)
        self.assertEqual(verdict["action"], "no")
        self.assertEqual(verdict["line"], "لأ — الهوا وحش النهاردة")

    def test_only_the_evening_is_called_out_when_only_the_evening_is_left(self):
        verdict = recommend(hour_rows([80, 90], uv=1.0), 2, 25.0, 50.0, 5.0, span="rest")
        self.assertEqual(verdict["line"], "لأ — الهوا وحش لباقي النهار")

    def test_harsh_sun_on_clean_air_says_wait(self):
        verdict = recommend(hour_rows([8, 8, 80, 80], uv=[9.0, 9.0, 1.0, 1.0]), 2, 25.0, 50.0, 5.0)
        self.assertEqual(verdict["action"], "wait")
        self.assertIn("الشمس حارقة", verdict["line"])

    def test_waiting_until_the_sun_drops_is_enough_when_the_air_holds(self):
        verdict = recommend(hour_rows([8, 9, 10, 10], uv=[9.0, 8.0, 1.0, 1.0]), 1, 25.0, 50.0, 5.0)
        self.assertEqual(verdict["action"], "open")

    def test_sun_that_never_drops_says_wait_for_the_rest_of_the_day(self):
        verdict = recommend(hour_rows([8, 8], uv=9.0), 2, 25.0, 50.0, 5.0)
        self.assertEqual(verdict["action"], "wait")
        self.assertIn("لباقي النهار", verdict["line"])

    def test_the_thresholds_are_the_callers(self):
        clean = hour_rows([8, 8], uv=1.0)
        self.assertEqual(recommend(clean, 2, 25.0, 50.0, 5.0)["action"], "open")
        self.assertEqual(recommend(clean, 2, 5.0, 50.0, 5.0)["action"], "no")


if __name__ == "__main__":
    unittest.main()


class MissingReadingTests(unittest.TestCase):
    """A hole in the forecast is unknown, never clean air and never zero."""

    def test_a_missing_particle_does_not_pass(self):
        row = {"time": "2026-12-20T00:00", "pm2_5": None, "pm10": 10.0}
        self.assertFalse(air_ok(row, 25.0, 50.0))
        row = {"time": "2026-12-20T00:00", "pm2_5": 5.0, "pm10": None}
        self.assertFalse(air_ok(row, 25.0, 50.0))

    def test_a_block_with_a_hole_is_skipped(self):
        series = rows([50, 40, None, 1, 1, 1, 60])
        start, value = cleanest_window(series, 2)
        self.assertEqual(start, "2026-12-20T03:00")
        self.assertAlmostEqual(value, 1.0)

    def test_only_holes_means_no_window(self):
        start, value = cleanest_window(rows([None, None, None]), 2)
        self.assertIsNone(start)
        self.assertIsNone(value)

    def test_worst_hour_ignores_holes(self):
        time, value = worst_hour(rows([5, None, 7]))
        self.assertEqual(time, "2026-12-20T02:00")
        self.assertAlmostEqual(value, 7.0)

    def test_mean_of_known_skips_holes(self):
        self.assertAlmostEqual(mean_known([10, None, 20]), 15.0)
        self.assertIsNone(mean_known([None, None]))

    def test_max_of_known_skips_holes(self):
        self.assertAlmostEqual(max_known([10, None, 20]), 20.0)
        self.assertIsNone(max_known([None]))


class HeadlineScopeTests(unittest.TestCase):
    """The console headline must not point at hours that have already gone."""

    def _run(self, now_iso, extra_args=()):
        import contextlib
        import io
        import sys

        hours = ["2026-12-20T{:02d}:00".format(i) for i in range(24)]
        # Dirty morning, clean midday, dirty afternoon, cleanest late evening.
        pm25 = [90.0] * 9 + [1.0] * 3 + [90.0] * 9 + [2.0] * 3
        air_rows = [{"time": t, "pm2_5": v, "pm10": 10.0, "dust": 1.0}
                    for t, v in zip(hours, pm25)]
        weather = {t: {"temperature": 20.0, "uv": 0.0} for t in hours}

        original_air, original_weather = air.hourly_series, air.weather_series
        original_argv = sys.argv
        air.hourly_series = lambda lat, lon: [dict(row) for row in air_rows]
        air.weather_series = lambda lat, lon: (weather, {"sunrise": None, "sunset": None}, now_iso)
        sys.argv = ["air.py"] + list(extra_args)
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                air.main()
        finally:
            air.hourly_series, air.weather_series = original_air, original_weather
            sys.argv = original_argv
        return buffer.getvalue()

    def test_default_mode_uses_the_hours_left(self):
        output = self._run("2026-12-20T18:30")
        self.assertIn("hours left", output)
        self.assertIn("from 21:00", output)

    def test_whole_day_uses_the_whole_day(self):
        output = self._run("2026-12-20T18:30", ["--whole-day"])
        self.assertIn("from 09:00", output)
        self.assertNotIn("hours left", output)
