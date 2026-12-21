# air-window

Whether to open the window today, and when: the air and the sun in one line.

```bash
python air.py --city cairo --whole-day
```

```
Air and sun today, Cairo (2026-12-20)

  افتح الشباك: أيوه — الهوا مقبول والشمس معتدلة من ١٢ لـ٢ الضهر

  cleanest 3 hours   from 12:00   average 16.1 ug/m3
  worst hour          20:00      105.4 ug/m3
  today on average    43.7 ug/m3
  the week before     48.9 ug/m3  (today is -11%)
  worst PM10 170.7 ug/m3, worst dust 3.0 ug/m3
  sunrise 06:46   sunset 16:59
  rules: PM2.5 <= 25.0 ug/m3, PM10 <= 50.0 ug/m3, UV <= 5.0

Hourly, every third hour:
  00:00  PM2.5   38.0  PM10   68.7  UV  0.0    11 C
  03:00  PM2.5   37.1  PM10   58.2  UV  0.0     9 C
  06:00  PM2.5   37.9  PM10   54.1  UV  0.0     7 C
  09:00  PM2.5   37.7  PM10   56.4  UV  1.3    10 C
  12:00  PM2.5   16.2  PM10   27.7  UV  3.8    18 C
  15:00  PM2.5   17.3  PM10   29.1  UV  2.1    21 C
  18:00  PM2.5   61.6  PM10   98.3  UV  0.0    18 C
  21:00  PM2.5   92.2  PM10  140.8  UV  0.0    14 C

A model forecast for a grid cell, not a measurement at your window.
The thresholds are the author's estimates, not a health standard or medical advice.
```

## The problem

In Egypt the air changes a lot inside one day. Traffic builds in the evening, a dust episode pushes PM10 up for a few hours, and the difference between noon and nine at night can be a factor of five. The sun changes the same way: at noon in June the UV index is brutal, at six in the evening it is nothing.

Anyone deciding whether to air out a flat needs both at once. Clean air at a time when the sun burns is not a good hour to open the window, and mild sun with a dust spike in it is worse. Weather apps show one number, or none. This tool names the stretch of today when both are acceptable, or says there is none.

## The one line

One short line in Egyptian Arabic, printed first:

```
افتح الشباك: أيوه — الهوا نضيف والشمس معتدلة من ٤ لـ٦ بعد الضهر
لأ — الهوا وحش لباقي النهار
استنى — الشمس حارقة لحد ٥ بعد الضهر، والهوا بعدها مش نضيف
```

`--brief` prints that line alone, with nothing around it, so it can go straight into a notification or a Telegram message:

```bash
python air.py --city fayoum --brief
python air.py --city cairo --brief --json    # --brief wins: still one line
```

The line answers three questions in order:

1. **Is there an hour today when the air is under both particle limits and the UV index is under its limit?** If yes, name the cleanest run of those hours and say whether the sun is mild or moderate over it.
2. **If not, is the air fine at some hour?** Then the sun is what blocks it: say when the UV drops, and say so when the air is expected to be bad by then anyway.
3. **Otherwise the air is the problem**, and the answer is no.

By default the line only judges the hours still ahead of you, because a window that already passed is not advice. `--whole-day` judges the whole day, including the morning you slept through. The `cleanest N hours` line above it follows the same rule, so the two never disagree: it reads `cleanest 3 hours left` by default and `cleanest 3 hours` with `--whole-day`.

## Cities

All 27 governorates of Egypt are built in, by name, and `cairo` is the default:

```bash
python air.py --city fayoum
python air.py --city "port said"
python air.py --city alexandria --hours 2
```

```
cairo  giza  alexandria  dakahlia (Mansoura)  sharqia (Zagazig)  qalyubia (Banha)
kafr el sheikh  gharbia (Tanta)  monufia (Shebin El Kom)  beheira (Damanhour)
damietta  port said  ismailia  suez  north sinai (Arish)  south sinai (El Tor)
fayoum  beni suef  minya  asyut  sohag  qena  luxor  aswan
red sea (Hurghada)  new valley (Kharga)  matrouh (Marsa Matruh)
```

Each entry is the capital city's centre, from OpenStreetMap (Nominatim), rounded to two decimals and checked on 2026-12-20. An unknown name stops the program and prints the list.

The table is a shortcut, not a limit: any point on earth works through coordinates, which override the city:

```bash
python air.py --lat 51.51 --lon -0.13    # London
python air.py --lat 24.71 --lon 46.68    # Riyadh
```

## What it does

- Reads hourly **PM2.5**, **PM10** and **dust** for a coordinate: seven days back and two days ahead.
- Reads hourly **temperature** and **UV index**, and the day's **sunrise and sunset**, for the same coordinate.
- Finds the cleanest block of hours today (`--hours`, default 3), the worst single hour, and today's average.
- Compares today's average with the days before it, so "43.7" becomes "-11% on the week".
- Reports the day's worst PM10 and dust, which is where a dust episode shows up first.
- Turns all of it into one line: open the window now, open it later at a named hour, wait for the sun, or don't.

## The rules

The recommendation is three explicit thresholds, written at the top of `air.py`, each changeable from the command line:

| Rule | Default | Flag |
| --- | --- | --- |
| PM2.5 at or under | 25 µg/m³ | `--pm25-max` |
| PM10 at or under | 50 µg/m³ | `--pm10-max` |
| UV index at or under | 5 | `--uv-max` |

An hour is **fit** when the PM2.5, the PM10 and the UV index are all at or under their limits. A window is the run of consecutive fit hours, cut at `--hours` hours or at the first unfit hour, whichever comes first. When several windows qualify, the one with the lowest mean PM2.5 wins, and ties go to the earliest, so the answer is stable from run to run.

```bash
python air.py --city cairo --pm25-max 15 --pm10-max 45 --uv-max 3    # stricter
python air.py --city alexandria --uv-max 7 --hours 2                 # ignore a mild sun
```

An hour with no UV reading counts as not known, never as mild sun, so a hole in the forecast cannot make the tool recommend opening the window.

## These are estimates, not medical advice

The three defaults are the author's rough idea of "worth opening the window". They are not health standards, they are not the WHO's values, and they are not a diagnosis. The WHO global air quality guidelines publish guideline values and interim targets for PM2.5 and PM10, and both of their 24-hour values are stricter than the defaults here, so if you care about health, read the guidelines at [who.int](https://www.who.int/news-room/questions-and-answers/item/who-global-air-quality-guidelines) and set the flags to numbers you can defend.

The UV index categories are the usual ones: 0 to 2 low, 3 to 5 moderate, 6 and up high. The default of 5 sits at the top of moderate.

If you have asthma, an allergy, or a respiratory condition, your doctor's advice beats this program.

## Where the numbers come from

- Particles: the [Open-Meteo air quality API](https://open-meteo.com/en/docs/air-quality-api), which serves the **CAMS** global atmospheric composition forecast: hourly `pm2_5`, `pm10` and `dust` in micrograms per cubic metre.
- Sun and temperature: the [Open-Meteo forecast API](https://open-meteo.com/en/docs), hourly `temperature_2m` and `uv_index`, daily `sunrise` and `sunset`, plus the current local time.

Both are free, need no key and no account. If either is unreachable the program stops with the error; it never falls back to a remembered value.

Worth knowing: on 14 December 2026 the air quality API returned zeros for every forecast hour in both Cairo and Berlin, a broken feed rather than clean air. The tool would have reported "the air is perfect". That is the failure mode of any single-source data tool, and it is why the README says where the numbers come from.

## The arithmetic

```
daily average   = sum of the day's hourly PM2.5 / number of hours
clean window    = the consecutive block of N hours with the lowest average
comparison      = (today - mean of the previous days) / mean of the previous days * 100
fit hour        = PM2.5 <= limit AND PM10 <= limit AND UV <= limit
recommended     = the run of fit hours with the lowest mean PM2.5, ties to the earliest
```

Nothing is smoothed and no hour is dropped. A missing particle value from the API counts as zero rather than breaking the run: that keeps the tool working on a partly empty response, and it can make a gap look like clean air, which is why the hourly table is printed.

## What this is not

- **Not a measurement.** CAMS is a model on a grid of roughly 10 km. Your street, your courtyard and the kitchen window facing a busy road are all inside one cell.
- **Not medical advice.** See above: the thresholds are estimates, and a doctor's guidance beats a forecast.
- **Not a dust-storm warning.** A real episode shows up as a PM10 spike, but by then the forecast has already told you what it thinks; treat a big PM10 number as a reason to check an official source.
- **Not a sunburn calculator.** The UV index here is the forecast at the top of the hour for one grid cell, not a dose for your skin.

## Run it

Python 3.8 or newer, no packages.

```bash
git clone https://github.com/escanor-A/air-window.git
cd air-window
python air.py                            # Cairo, the hours still ahead
python air.py --city fayoum --brief      # one line only
python air.py --city alexandria --hours 2
python air.py --city cairo --whole-day
python air.py --city cairo --json
python air.py --lat 51.51 --lon -0.13    # anywhere else, by coordinates
```

Coordinates can be copied from any map by right-clicking a point, in `lat,lon` order.

## Tests

```bash
python -m unittest -v test_air
```

The tests cover the average, the window search (including ties and a series shorter than the window), the worst hour, the comparison in both directions, the city table (27 entries, case-insensitive lookup, coordinates overriding a city name, the two rejected inputs), the two rules with their boundaries, the fit-window search, the Arabic clock and number formatting, the three recommendation outcomes, a missing reading never counting as clean air, and the headline using only the hours left unless `--whole-day` is given. They need no network.

## Layout

```
air.py        the 27-governorate table, both fetches, the clean window, the
              comparison, the rules and the Arabic line
test_air.py   unit tests for all of it, offline
SHARH-AR.md   شرح بالعامية المصرية: الفكرة والحسبة والكود سطر بسطر
```

## Licence

MIT.
