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

# The 27 governorates of Egypt, with the coordinates of each capital city.
# Coordinates are city centres from OpenStreetMap (Nominatim), rounded to two
# decimals and checked on 2026-12-20. Any other place on earth works through
# --lat and --lon, so this table is a shortcut, not a limit.
CITIES = {
    "cairo": (30.04, 31.24),
    "giza": (29.99, 31.21),
    "alexandria": (31.20, 29.90),
    "dakahlia": (31.04, 31.39),       # Mansoura
    "sharqia": (30.59, 31.50),        # Zagazig
    "qalyubia": (30.46, 31.18),       # Banha
    "kafr el sheikh": (31.38, 30.85),
    "gharbia": (30.78, 31.00),        # Tanta
    "monufia": (30.55, 31.01),        # Shebin El Kom
    "beheira": (31.04, 30.47),        # Damanhour
    "damietta": (31.42, 31.82),
    "port said": (31.26, 32.31),
    "ismailia": (30.60, 32.28),
    "suez": (29.97, 32.54),
    "north sinai": (31.12, 33.80),    # Arish
    "south sinai": (28.24, 33.62),    # El Tor
    "fayoum": (29.31, 30.84),
    "beni suef": (28.84, 30.85),
    "minya": (28.21, 30.91),
    "asyut": (27.18, 31.19),
    "sohag": (26.76, 32.09),
    "qena": (26.24, 32.91),
    "luxor": (25.70, 32.65),
    "aswan": (24.09, 32.90),
    "red sea": (27.22, 33.83),        # Hurghada
    "new valley": (25.45, 30.54),     # Kharga
    "matrouh": (31.35, 27.24),        # Marsa Matruh
}



def resolve_location(city, lat, lon):
    """Coordinates from --lat/--lon when given, otherwise from the city name.

    Returns (lat, lon, name), where name is None for a bare coordinate.
    """
    if lat is not None and lon is not None:
        return lat, lon, None
    if lat is not None or lon is not None:
        raise SystemExit("give both --lat and --lon, or neither")
    key = " ".join(city.lower().split())
    if key not in CITIES:
        raise SystemExit(
            "unknown city {!r}. Choose one of: {} -- or pass --lat and --lon.".format(
                city, ", ".join(sorted(CITIES))
            )
        )
    latitude, longitude = CITIES[key]
    return latitude, longitude, key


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
    parser.add_argument("--city", default="cairo",
                        help="governorate name from the built-in list (default: cairo)")
    parser.add_argument("--lat", type=float, help="latitude, overrides --city")
    parser.add_argument("--lon", type=float, help="longitude, overrides --city")
    parser.add_argument("--hours", type=int, default=3, help="length of the clean window (default 3)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    if not 1 <= args.hours <= 12:
        raise SystemExit("--hours must be between 1 and 12")

    lat, lon, city = resolve_location(args.city, args.lat, args.lon)
    rows = hourly_series(lat, lon)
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
        "city": city,
        "latitude": lat,
        "longitude": lon,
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

    label = city.title() if city else "{:.2f}, {:.2f}".format(lat, lon)
    print("PM2.5 in the air today, {} ({})".format(label, today))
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
