"""When the air in your city is cleanest today, and whether to open the window.

The Open-Meteo air quality API publishes hourly PM2.5, PM10 and dust from the
CAMS model. The Open-Meteo forecast API publishes hourly temperature and UV
index, the day's sunrise and sunset, and the local clock. This reads a week of
the particles and two days of the weather, and answers one question: is there
a stretch today when the air is clean and the sun is mild enough to open the
window, and when is it.

    python air.py --lat 30.06 --lon 31.25
    python air.py --city fayoum --brief
    python air.py --city alexandria --hours 2 --json

The recommendation comes from three thresholds written in this file and
changeable from the command line. They are rough estimates of "worth opening
the window", not a health standard and not medical advice.
"""

import argparse
import json
import urllib.parse
import urllib.request
from datetime import date

AIR_API = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_API = "https://api.open-meteo.com/v1/forecast"

# The APIs are asked for local times in this zone, so the hours the program
# compares are the hours on the wall in Egypt, not UTC.
TIMEZONE = "Africa/Cairo"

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

# Defaults for the three rules, in the units the APIs report: micrograms per
# cubic metre for the particles, a plain number for the UV index. These are
# the author's estimates of "worth opening the window" and every one of them
# can be changed with a flag. They are not health standards: the WHO global
# air quality guidelines set 24-hour guideline values for both particles, and
# both are stricter than these two. Read them at who.int before treating any
# number here as a limit worth keeping.
PM25_MAX = 25.0
PM10_MAX = 50.0
UV_MAX = 5.0

ARABIC_DIGITS = str.maketrans("0123456789", "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")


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
            "timezone": TIMEZONE,
            "past_days": past_days,
            "forecast_days": forecast_days,
        }
    )
    data = fetch_json("{}?{}".format(AIR_API, query))
    hourly = data["hourly"]
    rows = []
    for stamp, pm25, pm10, dust in zip(
        hourly["time"], hourly["pm2_5"], hourly["pm10"], hourly["dust"]
    ):
        rows.append(
            {
                "time": stamp,
                "pm2_5": pm25,
                "pm10": pm10,
                "dust": dust,
            }
        )
    return rows


def weather_series(lat, lon, forecast_days=2):
    """Hourly temperature and UV index, today's sun, and the local clock.

    Returns (hours, sun, now). `hours` maps an ISO hour to its temperature and
    UV index, `sun` holds the day's sunrise and sunset, and `now` is the
    location's current local time as the API reports it -- which is also how
    the program knows which hours of today are still ahead of you.
    """
    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,uv_index",
            "daily": "sunrise,sunset",
            "current": "temperature_2m,uv_index",
            "timezone": TIMEZONE,
            "forecast_days": forecast_days,
        }
    )
    data = fetch_json("{}?{}".format(WEATHER_API, query))
    hourly = data["hourly"]
    hours = {}
    for stamp, temperature, uv in zip(
        hourly["time"], hourly["temperature_2m"], hourly["uv_index"]
    ):
        hours[stamp] = {"temperature": temperature, "uv": uv}
    daily = data.get("daily") or {}
    sun = {
        "sunrise": (daily.get("sunrise") or [None])[0],
        "sunset": (daily.get("sunset") or [None])[0],
    }
    now = (data.get("current") or {}).get("time")
    return hours, sun, now


def add_weather(rows, hours):
    """Attach temperature and UV index to the air rows, matched by hour.

    A missing hour keeps None for both, and None UV is treated later as "not
    known", never as clean sun: the tool does not claim the sun is mild when
    it has no UV reading.
    """
    for row in rows:
        extra = hours.get(row["time"]) or {}
        row["temperature"] = extra.get("temperature")
        row["uv"] = extra.get("uv")
    return rows


def mean(values):
    """Average of a list, or 0 for an empty one."""
    return sum(values) / len(values) if values else 0.0


def mean_known(values):
    """Average of the readings that exist, or None when none do."""
    known = [value for value in values if value is not None]
    return sum(known) / len(known) if known else None


def max_known(values):
    """Largest reading that exists, or None when none do."""
    known = [value for value in values if value is not None]
    return max(known) if known else None


def cleanest_window(rows, hours=3, key="pm2_5"):
    """The consecutive block of `hours` with the lowest average, as (start, mean).

    Ties go to the earliest block, so the answer is stable.
    """
    if hours < 1:
        raise ValueError("window length must be at least one hour")
    if len(rows) < hours:
        return None, None
    best_index = None
    best_value = None
    for start in range(len(rows) - hours + 1):
        values = [row[key] for row in rows[start:start + hours]]
        if any(value is None for value in values):
            continue  # a block with a hole in it is not a block
        block = mean(values)
        if best_value is None or block < best_value:
            best_index, best_value = start, block
    if best_index is None:
        return None, None
    return rows[best_index]["time"], best_value


def worst_hour(rows, key="pm2_5"):
    """The single dirtiest hour, as (time, value)."""
    known = [row for row in rows if row.get(key) is not None]
    if not known:
        return None, None
    worst = max(known, key=lambda row: row[key])
    return worst["time"], worst[key]


def comparison(today_value, baseline_value):
    """How far today sits from a baseline, as a percentage.

    None when either side is unknown or the baseline is zero, so a gap in the
    data never turns into a percentage.
    """
    if today_value is None or baseline_value is None or baseline_value <= 0:
        return None
    return (today_value - baseline_value) / baseline_value * 100.0


def air_ok(row, pm25_max, pm10_max):
    """True when both particle readings are present and at or under their limits.

    A missing reading is not clean air: an hour the model has no number for
    never passes, the same way a missing UV reading never passes sun_ok.
    """
    pm25 = row.get("pm2_5")
    pm10 = row.get("pm10")
    if pm25 is None or pm10 is None:
        return False
    return pm25 <= pm25_max and pm10 <= pm10_max


def sun_ok(row, uv_max):
    """True when the UV index is at or under its limit.

    An hour with no UV reading counts as not known, so it never passes.
    """
    uv = row.get("uv")
    return uv is not None and uv <= uv_max


def best_block(rows, length, pm25_max, pm10_max, uv_max):
    """The cleanest run of hours that is fit for an open window.

    A run is the consecutive acceptable hours starting at one hour, cut at
    `length` hours or at the first unacceptable hour, whichever comes first.
    The lowest mean PM2.5 wins and ties go to the earliest run, so the answer
    is stable. Returns (start, end) indices, or (None, None) when no hour in
    the list is fit.
    """
    if length < 1:
        raise ValueError("block length must be at least one hour")
    best = None
    for start in range(len(rows)):
        end = start
        while (
            end < len(rows)
            and end - start < length
            and air_ok(rows[end], pm25_max, pm10_max)
            and sun_ok(rows[end], uv_max)
        ):
            end += 1
        if end == start:
            continue
        value = mean([row["pm2_5"] for row in rows[start:end]])
        if best is None or value < best[0]:
            best = (value, start, end)
    if best is None:
        return None, None
    return best[1], best[2]


def rounded(value):
    """One decimal for JSON, or None when there is no reading."""
    return None if value is None else round(value, 1)


def ug(value):
    """A particle reading for the console, or a dash when there is none."""
    return "-" if value is None else "{:.1f} ug/m3".format(value)


def num(value):
    """A reading with one decimal, or a dash when there is none."""
    return "-" if value is None else "{:.1f}".format(value)


def ar_number(value):
    """A number with the Arabic-Indic digits Egyptians read, as a string."""
    return str(value).translate(ARABIC_DIGITS)


def ar_clock(hour):
    """An hour of the day the way it is said in Egypt, as (number, part of day).

    Sixteen becomes ("4", "بعد الضهر"); one in the morning becomes ("1", "الصبح").
    """
    hour = hour % 24
    if hour == 0:
        return ar_number(12), "بالليل"
    if hour < 5:
        return ar_number(hour), "بعد نص الليل"
    if hour < 12:
        return ar_number(hour), "الصبح"
    if hour == 12:
        return ar_number(12), "الضهر"
    if hour < 17:
        return ar_number(hour - 12), "بعد الضهر"
    return ar_number(hour - 12), "بالليل"


def window_phrase(start_hour, end_hour):
    """A run of hours as one phrase: "من ٤ لـ٦ بعد الضهر".

    The end hour is the last hour inside the run, not the hour after it. The
    part of the day is said once, taken from the first hour, unless the run
    crosses noon or midnight and both halves need naming.
    """
    first, first_part = ar_clock(start_hour)
    last, last_part = ar_clock(end_hour)
    start_hour = start_hour % 24
    end_hour = end_hour % 24
    if start_hour == end_hour:
        return "الساعة {} {}".format(first, first_part)
    crosses = (start_hour < 12) != (end_hour < 12)
    if not crosses:
        return "من {} لـ{} {}".format(first, last, first_part)
    return "من {} {} لـ{} {}".format(first, first_part, last, last_part)


def recommend(rows, length, pm25_max, pm10_max, uv_max, span="day"):
    """One short line in Egyptian Arabic: open now or later, wait, or don't.

    Three outcomes, checked in this order:

    * a fit stretch exists -- the air is under both particle limits and the UV
      index is under its limit -- so the window can be opened then;
    * the air is fine at some hour but the sun is not, so wait for the UV to
      drop, and say so when the air is expected to turn bad by then;
    * the air never gets under the limits, so the answer is no.

    `span` says what the hours cover: "day" for the whole of today, "rest" for
    the hours still ahead, so the "no" line does not call a whole day bad when
    only the evening is.

    Returns a dict with the action, the line, and the hours when there are any.
    """
    start, end = best_block(rows, length, pm25_max, pm10_max, uv_max)
    if start is not None:
        block = rows[start:end]
        peak_uv = max(row.get("uv") or 0.0 for row in block)
        if mean([row["pm2_5"] for row in block]) <= pm25_max / 2.0:
            air = "الهوا نضيف"
        else:
            air = "الهوا مقبول"
        first = int(block[0]["time"][11:13])
        last = int(block[-1]["time"][11:13])
        phrase = window_phrase(first, last)
        if peak_uv <= 0.0:
            line = "افتح الشباك: أيوه — {} {}".format(air, phrase)
        else:
            sun = "الشمس خفيفة" if peak_uv <= 2.0 else "الشمس معتدلة"
            line = "افتح الشباك: أيوه — {} و{} {}".format(air, sun, phrase)
        return {
            "action": "open",
            "line": line,
            "from": block[0]["time"],
            "to": block[-1]["time"],
            "peak_uv": round(peak_uv, 1),
        }

    first_air = None
    for index, row in enumerate(rows):
        if air_ok(row, pm25_max, pm10_max):
            first_air = index
            break
    if first_air is None:
        if span == "rest":
            line = "لأ — الهوا وحش لباقي النهار"
        else:
            line = "لأ — الهوا وحش النهاردة"
        return {
            "action": "no",
            "line": line,
            "from": None,
            "to": None,
            "peak_uv": None,
        }

    drop = None
    for index in range(first_air, len(rows)):
        uv = rows[index].get("uv")
        if uv is not None and uv <= uv_max:
            drop = index
            break
    if drop is None:
        return {
            "action": "wait",
            "line": "استنى — الشمس حارقة لباقي النهار",
            "from": None,
            "to": None,
            "peak_uv": None,
        }

    hour = int(rows[drop]["time"][11:13])
    number, part = ar_clock(hour)
    when = "{} {}".format(number, part)
    if air_ok(rows[drop], pm25_max, pm10_max):
        line = "استنى — الشمس حارقة لحد {}".format(when)
    else:
        line = "استنى — الشمس حارقة لحد {}، والهوا بعدها مش نضيف".format(when)
    return {
        "action": "wait",
        "line": line,
        "from": None,
        "to": None,
        "peak_uv": None,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Cleanest hours of air today, the sun over them, and one line saying whether to open the window."
    )
    parser.add_argument("--city", default="cairo",
                        help="governorate name from the built-in list (default: cairo)")
    parser.add_argument("--lat", type=float, help="latitude, overrides --city")
    parser.add_argument("--lon", type=float, help="longitude, overrides --city")
    parser.add_argument("--hours", type=int, default=3,
                        help="length of the recommended window in hours (default 3)")
    parser.add_argument("--pm25-max", type=float, default=PM25_MAX,
                        help="PM2.5 above which the air is not fit to open the window, ug/m3 (default {})".format(PM25_MAX))
    parser.add_argument("--pm10-max", type=float, default=PM10_MAX,
                        help="PM10 above which the air is not fit to open the window, ug/m3 (default {})".format(PM10_MAX))
    parser.add_argument("--uv-max", type=float, default=UV_MAX,
                        help="UV index above which the sun is too harsh, (default {})".format(UV_MAX))
    parser.add_argument("--whole-day", action="store_true",
                        help="judge the whole day, including the hours that already passed")
    parser.add_argument("--brief", action="store_true",
                        help="print only the recommendation line, for a notification")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    if not 1 <= args.hours <= 12:
        raise SystemExit("--hours must be between 1 and 12")
    for name, value in (("--pm25-max", args.pm25_max), ("--pm10-max", args.pm10_max), ("--uv-max", args.uv_max)):
        if value < 0:
            raise SystemExit("{} must not be negative".format(name))

    lat, lon, city = resolve_location(args.city, args.lat, args.lon)
    rows = hourly_series(lat, lon)
    try:
        weather_hours, sun, now = weather_series(lat, lon)
    except Exception as error:
        raise SystemExit("the weather forecast is unavailable: {}".format(error))
    add_weather(rows, weather_hours)

    today = (now or date.today().isoformat())[:10]
    today_rows = [row for row in rows if row["time"].startswith(today)]
    earlier = [row for row in rows if row["time"][:10] < today]
    if not today_rows:
        raise SystemExit("the forecast returned nothing for today")

    whole_day = args.whole_day or not now
    if whole_day:
        candidates = today_rows
    else:
        current_hour = now[:13] + ":00"
        candidates = [row for row in today_rows if row["time"] >= current_hour]

    # In the default mode the headline must not point at hours that are gone.
    window_rows = today_rows if whole_day else candidates
    window_start, window_value = cleanest_window(window_rows, args.hours)
    worst_time, worst_value = worst_hour(today_rows)
    today_mean = mean_known([row["pm2_5"] for row in today_rows])
    baseline = mean_known([row["pm2_5"] for row in earlier]) if earlier else None
    change = comparison(today_mean, baseline)
    verdict = recommend(
        candidates, args.hours, args.pm25_max, args.pm10_max, args.uv_max,
        span="day" if whole_day else "rest",
    )

    result = {
        "city": city,
        "latitude": lat,
        "longitude": lon,
        "date": today,
        "window_hours": args.hours,
        "cleanest_window_start": window_start,
        "cleanest_window_pm2_5": None if window_value is None else round(window_value, 1),
        "cleanest_window_scope": "day" if whole_day else "rest",
        "worst_hour": worst_time,
        "worst_hour_pm2_5": None if worst_value is None else round(worst_value, 1),
        "today_mean_pm2_5": None if today_mean is None else round(today_mean, 1),
        "previous_days_mean_pm2_5": None if baseline is None else round(baseline, 1),
        "change_percent": None if change is None else round(change, 1),
        "today_max_pm10": rounded(max_known([row["pm10"] for row in today_rows])),
        "today_max_dust": rounded(max_known([row["dust"] for row in today_rows])),
        "sunrise": sun["sunrise"],
        "sunset": sun["sunset"],
        "recommendation": verdict,
        "thresholds": {
            "pm2_5_max": args.pm25_max,
            "pm10_max": args.pm10_max,
            "uv_max": args.uv_max,
        },
        "judged_from": candidates[0]["time"] if candidates else None,
        "hours": [
            {
                "time": row["time"][11:16],
                "pm2_5": row["pm2_5"],
                "pm10": row["pm10"],
                "dust": row["dust"],
                "uv": row["uv"],
                "temperature": row["temperature"],
            }
            for row in today_rows
        ],
    }

    if args.brief:
        print(verdict["line"])
        return

    if args.json:
        print(json.dumps(result, indent=2))
        return

    label = city.title() if city else "{:.2f}, {:.2f}".format(lat, lon)
    print("Air and sun today, {} ({})".format(label, today))
    print()
    print("  " + verdict["line"])
    print()
    window_label = "cleanest {} hours".format(args.hours) if whole_day \
        else "cleanest {} hours left".format(args.hours)
    print("  {:<22}from {}   average {}".format(
        window_label, (window_start or "--:--")[11:16], ug(window_value)))
    print("  worst hour          {}      {}".format((worst_time or "--:--")[11:16], ug(worst_value)))
    print("  today on average    {}".format(ug(today_mean)))
    if change is not None:
        print("  the week before     {}  (today is {:+.0f}%)".format(ug(baseline), change))
    print("  worst PM10 {}, worst dust {}".format(
        ug(result["today_max_pm10"]), ug(result["today_max_dust"])))
    print("  sunrise {}   sunset {}".format((sun["sunrise"] or "?")[11:16], (sun["sunset"] or "?")[11:16]))
    print("  rules: PM2.5 <= {} ug/m3, PM10 <= {} ug/m3, UV <= {}".format(
        args.pm25_max, args.pm10_max, args.uv_max))
    print()
    print("Hourly, every third hour:")
    for row in today_rows[::3]:
        temperature = "-" if row["temperature"] is None else "{:.0f}".format(row["temperature"])
        print("  {:<6} PM2.5 {:>6}  PM10 {:>6}  UV {:>4}  {:>4} C".format(
            row["time"][11:16], num(row["pm2_5"]), num(row["pm10"]),
            num(row["uv"]), temperature))
    print()
    print("A model forecast for a grid cell, not a measurement at your window.")
    print("The thresholds are the author's estimates, not a health standard or medical advice.")


if __name__ == "__main__":
    main()
