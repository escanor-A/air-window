# air-window

When the air in your city is cleanest today, and how today compares with the week around it.

```bash
python air.py --city cairo
```

```
PM2.5 in the air today, Cairo (2026-12-20)

  cleanest 3 hours   from 12:00   average 16.1 ug/m3
  worst hour          20:00      105.4 ug/m3
  today on average    43.7 ug/m3
  the week before     48.9 ug/m3  (today is -11%)
  worst PM10 170.7 ug/m3, worst dust 3.0 ug/m3

Hourly PM2.5, every third hour:
  00:00     38.0
  03:00     37.1
  06:00     37.9
  09:00     37.7
  12:00     16.2
  15:00     17.3
  18:00     61.6
  21:00     92.2
```

## The problem

In Egypt the air changes a lot inside one day. Traffic builds in the evening, a dust episode pushes PM10 up for a few hours, and the difference between noon and nine at night can be a factor of five. People with asthma or allergies, parents with a pram, and anyone planning to air out a flat all make the same decision with no information: now or later?

Weather apps show temperature and wind. They rarely show particles, and when they do it is one number for the whole day. This tool gives the shape of the day and names the cleanest stretch of it.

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
- Finds the cleanest block of hours today (`--hours`, default 3), the worst single hour, and today's average.
- Compares today's average with the days before it, so "43.7" becomes "-11% on the week".
- Reports the day's worst PM10 and dust, which is where a dust episode shows up first.

## Where the numbers come from

The [Open-Meteo air quality API](https://open-meteo.com/en/docs/air-quality-api), which serves the **CAMS** global atmospheric composition forecast: hourly `pm2_5`, `pm10` and `dust` in micrograms per cubic metre. Free, no key, no account. If the API is unreachable the program stops with the error; it never falls back to a remembered value.

Worth knowing: on 14 December 2026 this API returned zeros for every forecast hour in both Cairo and Berlin, a broken feed rather than clean air. The tool would have reported "the air is perfect". That is the failure mode of any single-source data tool, and it is why the README says where the numbers come from.

## Why there is no "safe" or "unsafe" label

The tool prints concentrations and a comparison, and does not convert them into a health verdict. Thresholds are a real thing: the WHO global air quality guidelines publish guideline values and interim targets for exactly these two pollutants, and they are the place to read them. Putting a number in this code that the author could not cite properly would make the tool look more certain than it is, so the number is not here.

What the tool does give you is the part a threshold cannot: the shape of today, and whether today is better or worse than the days around it.

## The arithmetic

```
daily average   = sum of the day's hourly PM2.5 / number of hours
clean window    = the consecutive block of N hours with the lowest average
comparison      = (today - mean of the previous days) / mean of the previous days * 100
```

Nothing is smoothed and no hour is dropped. A missing value from the API counts as zero rather than breaking the run: that keeps the tool working on a partly empty response, and it can make a gap look like clean air, which is why the hourly table is printed.

## What this is not

- **Not a measurement.** CAMS is a model on a grid of roughly 10 km. Your street, your courtyard and the kitchen window facing a busy road are all inside one cell.
- **Not medical advice.** If you have a respiratory condition, your doctor's guidance beats a forecast.
- **Not a dust-storm warning.** A real episode shows up as a PM10 spike, but by then the forecast has already told you what it thinks; treat a big PM10 number as a reason to check an official source.

## Run it

Python 3.8 or newer, no packages.

```bash
git clone https://github.com/escanor-A/air-window.git
cd air-window
python air.py                       # Cairo
python air.py --city fayoum
python air.py --city alexandria --hours 2
python air.py --city cairo --json
python air.py --lat 51.51 --lon -0.13    # anywhere else, by coordinates
```

Coordinates can be copied from any map by right-clicking a point, in `lat,lon` order.

## Tests

```bash
python -m unittest -v test_air
```

The tests cover the average, the window search (including ties and a series shorter than the window), the worst hour, the comparison in both directions, and the city table: 27 entries, case-insensitive lookup, coordinates overriding a city name, and the two rejected inputs. They need no network.

## Layout

```
air.py        the 27-governorate table, the fetch, the clean window, the comparison
test_air.py   unit tests for the window and comparison maths
```

## Licence

MIT.
