"""When the air in your city is cleanest today, from the forecast of particles.

The Open-Meteo air quality API publishes hourly PM2.5, PM10 and dust from the
CAMS model. This reads a week of it plus two days ahead, and answers one
question: which hours today have the least fine dust in them, and how does
today compare with the week around it.

    python air.py --lat 30.06 --lon 31.25
    python air.py --lat 29.31 --lon 30.84 --hours 2 --json
"""

import argparse
import json
import urllib.parse
import urllib.request
from datetime import date

API = "https://air-quality-api.open-meteo.com/v1/air-quality"


def fetch_json(url, timeout=30):
    """GET a URL and return the decoded JSON body."""
    request = urllib.request.Request(url, headers={"User-Agent": "air-window"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def hourly_series(lat, lon, past_days=7, forecast_days=2):
    """Hourly PM2.5, PM10 and dust as a list of dicts, oldest first."""
    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": "pm2_5,pm10,dust",
            "timezone": "Africa/Cairo",
            "past_days": past_days,
            "forecast_days": forecast_days,
        }
    )
    data = fetch_json("{}?{}".format(API, query))
    hourly = data["hourly"]
    rows = []
    for stamp, pm25, pm10, dust in zip(
        hourly["time"], hourly["pm2_5"], hourly["pm10"], hourly["dust"]
    ):
        rows.append(
            {
                "time": stamp,
                "pm2_5": pm25 if pm25 is not None else 0.0,
                "pm10": pm10 if pm10 is not None else 0.0,
                "dust": dust if dust is not None else 0.0,
            }
        )
    return rows


def mean(values):
    """Average of a list, or 0 for an empty one."""
    return sum(values) / len(values) if values else 0.0


def cleanest_window(rows, hours=3, key="pm2_5"):
    """The consecutive block of `hours` with the lowest average, as (start, mean).

    Ties go to the earliest block, so the answer is stable.
    """
    if hours < 1:
        raise ValueError("window length must be at least one hour")
    if len(rows) < hours:
        return None, 0.0
    best_index = 0
    best_value = None
    for start in range(len(rows) - hours + 1):
        block = mean([row[key] for row in rows[start:start + hours]])
        if best_value is None or block < best_value:
            best_index, best_value = start, block
    return rows[best_index]["time"], best_value


def worst_hour(rows, key="pm2_5"):
    """The single dirtiest hour, as (time, value)."""
    if not rows:
        return None, 0.0
    worst = max(rows, key=lambda row: row[key])
    return worst["time"], worst[key]


def comparison(today_value, baseline_value):
    """How far today sits from a baseline, as a percentage. None when the baseline is zero."""
    if baseline_value <= 0:
        return None
    return (today_value - baseline_value) / baseline_value * 100.0


def main():
    parser = argparse.ArgumentParser(description="Cleanest hours of air today, from the particle forecast.")
    parser.add_argument("--lat", type=float, required=True, help="latitude")
    parser.add_argument("--lon", type=float, required=True, help="longitude")
    parser.add_argument("--hours", type=int, default=3, help="length of the clean window (default 3)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    if not 1 <= args.hours <= 12:
        raise SystemExit("--hours must be between 1 and 12")

    rows = hourly_series(args.lat, args.lon)
    today = date.today().isoformat()
    today_rows = [row for row in rows if row["time"].startswith(today)]
    earlier = [row for row in rows if row["time"][:10] < today]
    if not today_rows:
        raise SystemExit("the forecast returned nothing for today")

    window_start, window_value = cleanest_window(today_rows, args.hours)
    worst_time, worst_value = worst_hour(today_rows)
    today_mean = mean([row["pm2_5"] for row in today_rows])
    baseline = mean([row["pm2_5"] for row in earlier]) if earlier else 0.0
    change = comparison(today_mean, baseline)

    result = {
        "latitude": args.lat,
        "longitude": args.lon,
        "date": today,
        "window_hours": args.hours,
        "cleanest_window_start": window_start,
        "cleanest_window_pm2_5": round(window_value, 1),
        "worst_hour": worst_time,
        "worst_hour_pm2_5": round(worst_value, 1),
        "today_mean_pm2_5": round(today_mean, 1),
        "previous_days_mean_pm2_5": round(baseline, 1),
        "change_percent": None if change is None else round(change, 1),
        "today_max_pm10": round(max(row["pm10"] for row in today_rows), 1),
        "today_max_dust": round(max(row["dust"] for row in today_rows), 1),
        "hours": [
            {"time": row["time"][11:16], "pm2_5": row["pm2_5"], "pm10": row["pm10"], "dust": row["dust"]}
            for row in today_rows
        ],
    }

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print("PM2.5 in the air today ({})".format(today))
    print()
    print("  cleanest {} hours   from {}   average {:.1f} ug/m3".format(
        args.hours, (window_start or "")[11:16], window_value))
    print("  worst hour          {}      {:.1f} ug/m3".format((worst_time or "")[11:16], worst_value))
    print("  today on average    {:.1f} ug/m3".format(today_mean))
    if change is not None:
        print("  the week before     {:.1f} ug/m3  (today is {:+.0f}%)".format(baseline, change))
    print("  worst PM10 {:.1f} ug/m3, worst dust {:.1f} ug/m3".format(
        result["today_max_pm10"], result["today_max_dust"]))
    print()
    print("Hourly PM2.5, every third hour:")
    for row in today_rows[::3]:
        print("  {:<6}{:>8.1f}".format(row["time"][11:16], row["pm2_5"]))
    print()
    print("A model forecast for a grid cell, not a measurement at your window.")


if __name__ == "__main__":
    main()
