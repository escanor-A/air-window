# شرح بالعامية المصرية

## المشكلة ببساطة

الهوا في مصر بيتغير كتير جوه اليوم الواحد. الزحمة بتبدأ بالليل، وعاصفة ترابية بترفع PM10 كام ساعة، والفرق بين الضهر وتاسعة بالليل ممكن يبقى خمس أضعاف. اللي عنده حساسية، أو أم عندها عربية طفل، أو حد عايز يفتح الشبابيك وينشف غسيل، كلهم بياخدوا نفس القرار من غير معلومة: دلوقتي ولا بعدين؟

والشمس بتتغير زي الهوا بالظبط: الضهر في يونيو الـ UV فيه بيلسع، وستة بالليل مفيش. اللي عايز يفتح الشباك محتاج الاتنين مع بعض، لأن هوا نضيف في وقت الشمس فيه حارقة مش ساعة كويسة، وشمس ناعمة مع عاصفة تراب مش أحسن.

تطبيقات الجو بتوريك الحرارة والريح، ونادرًا الجزيئات، ولو ورّتك بتبقى رقم واحد لليوم كله. الأداة دي بتوريك **شكل اليوم**، وبتسمّي أنضف فترة فيه، وفي الآخر بتطلعلك **سطر واحد**: تفتح الشباك ولا لأ، وامتى.

## من فين الأرقام

- الجزيئات من [Open-Meteo air quality API](https://open-meteo.com/en/docs/air-quality-api)، اللي بيقدّم توقعات **CAMS** العالمية: `pm2_5` و`pm10` و`dust` كل ساعة، بالميكروجرام لكل متر مكعب.
- الشمس والحرارة من [Open-Meteo forecast API](https://open-meteo.com/en/docs): `temperature_2m` و`uv_index` كل ساعة، و`sunrise` و`sunset` لليوم، وكمان الوقت المحلي الحالي.

الاتنين مجانيين ومش محتاجين key ولا حساب.

ملحوظة مهمة: يوم 14 ديسمبر 2026 الـ API رجّع أصفار في كل ساعات التوقع لكل من القاهرة وبرلين، يعني المصدر كان واقع مش الهوا نضيف. الأداة ساعتها كانت هتقول "الهوا ممتاز". ده أخطر شكل فشل في أي أداة بتعتمد على مصدر واحد، وعلشان كده الـ README بيقول الأرقام جاية من فين.

## الحدود اللي في الكود

الأداة بقت بتطلع حكم واحد مبني على تلات حدود مكتوبة في أول `air.py`، وكل واحدة بتتغير من الـ command line:

| الحد | الافتراضي | الفلاج |
| --- | --- | --- |
| PM2.5 أقل من أو يساوي | 25 ميكروجرام/م³ | `--pm25-max` |
| PM10 أقل من أو يساوي | 50 ميكروجرام/م³ | `--pm10-max` |
| UV index أقل من أو يساوي | 5 | `--uv-max` |

الساعة بتبقى **مناسبة** لما التلاتة كلهم تحت الحد. والفترة بتبقى أطول بلوك متتالي من الساعات المناسبة، بيتقطع عند `--hours` ساعة أو عند أول ساعة مش مناسبة. لو أكتر من بلوك مناسب، اللي متوسط PM2.5 فيه أقل بيكسب، والتعادل بيروح للأول.

الأرقام دي **تقديرات** لـ"يستاهل تفتح الشباك"، مش معايير صحية ولا نصيحة طبية. إرشادات منظمة الصحة العالمية للهوا فيها قيم للجزيئات، وقيم الـ 24 ساعة عندها أشد من الافتراضيات دي، فلو الموضوع صحي اقرا الإرشادات من [who.int](https://www.who.int/news-room/questions-and-answers/item/who-global-air-quality-guidelines) وظبط الفلاجز على أرقام تقدر تدافع عنها. والـ UV: من 0 لـ2 منخفض، من 3 لـ5 متوسط، من 6 وطالع عالي، فالافتراضي 5 آخر المتوسط.

```bash
python air.py --city cairo --pm25-max 15 --pm10-max 45 --uv-max 3   # أشد
python air.py --city alexandria --uv-max 7 --hours 2                # شمس ناعمة، تجاهلها
```

## السطر الواحد

```
افتح الشباك: أيوه — الهوا نضيف والشمس معتدلة من ٤ لـ٦ بعد الضهر
لأ — الهوا وحش لباقي النهار
استنى — الشمس حارقة لحد ٥ بعد الضهر، والهوا بعدها مش نضيف
```

التلات نتايج بترتيب:

1. **فيه بلوك مناسب** (هوا تحت الحدين + شمس تحت حدها) → "أيوه"، وبيسمّي أنضف بلوك، وبيقول لو الشمس خفيفة ولا معتدلة فوقه.
2. **مفيش بلوك، بس فيه ساعة هواها تمام** → الشمس هي المانع، فالسطر بيقول لحد امتى الشمس حارقة، ولو الهوا متوقع يوحش بعد كده بيقول كمان.
3. **مفيش ساعة هواها تمام** → "لأ".

بشكل افتراضي الأداة بتحكم على **الساعات اللي لسه جاية** بس، لأن فترة عدّت خلاص مش نصيحة. `--whole-day` بيحكم على اليوم كله. و`--brief` بيطبع السطر لوحده من غير أي حاجة حواليه، علشان يتحط في إشعار أو يتبعت على تليجرام:

```bash
python air.py --city fayoum --brief
python air.py --city cairo --brief --json    # --brief بيكسب: سطر واحد برضه
```

## الحسبة (قبل الكود)

```
متوسط اليوم = مجموع قراءات الساعة ÷ عدد الساعات
أنضف فترة = أطول بلوك متتالي من N ساعة بأقل متوسط
المقارنة = (النهاردة - متوسط الأيام اللي فاتت) ÷ متوسط الأيام اللي فاتت × 100
ساعة مناسبة = PM2.5 تحت الحد وPM10 تحت الحد والـ UV تحت الحد
التوصية = بلوك الساعات المناسبة اللي متوسط PM2.5 فيه أقل، والتعادل للأول
```

مفيش تنعيم، ومفيش ساعة بتتشال، والقيمة الناقصة من الـ API بتتحسب صفر بدل ما توقف البرنامج. الاختيار ده مقايضة: بيخلي الأداة تكمل لو الرد ناقص، وممكن يخلي الفراغ يبان هوا نضيف، وعلشان كده الجدول بالساعة مطبوع علشان تشوف بعينك.

## المدن: 27 محافظة

الجدول جوه الكود اسمه `CITIES`، فيه الـ 27 محافظة بإحداثيات عاصمة كل واحدة، والمفتاح اسم المحافظة بالإنجليزي بحروف صغيرة:

```python
CITIES = {
    "cairo": (30.04, 31.24),
    "fayoum": (29.31, 30.84),
    ...
}
```

- الإحداثيات دي مراكز المدن من OpenStreetMap (Nominatim)، مقرّبة لرقمين عشريين، واتفحصت يوم 2026-12-20. المصدر مكتوب فوق الجدول في الكود نفسه.
- الافتراضي القاهرة، فأي حد يشغّل البرنامج من غير أي flag بياخد القاهرة.
- أي اسم مش موجود بيوقف البرنامج ويطبع قائمة الأسماء المتاحة، بدل ما يخمّن.
- الجدول ده **shortcut** مش حد: أي نقطة على الأرض بتشتغل بـ `--lat` و`--lon`، والاتنين بيكسبوا على اسم المدينة لو اتبعتوا.

```python
def resolve_location(city, lat, lon):
    if lat is not None and lon is not None:
        return lat, lon, None
    if lat is not None or lon is not None:
        raise SystemExit("give both --lat and --lon, or neither")
    key = " ".join(city.lower().split())
    if key not in CITIES:
        raise SystemExit("unknown city {!r}. Choose one of: {}".format(city, ", ".join(sorted(CITIES))))
    latitude, longitude = CITIES[key]
    return latitude, longitude, key
```

- الدالة دي بتقرر **مصدر الإحداثيات** قبل أي شبكة، وترجع كمان اسم المدينة علشان الطباعة تقول "Fayoum" مش رقمين.
- `" ".join(city.lower().split())` بتشيل المسافات الزيادة وتوحّد الحروف، فـ `" Port  Said "` و`"port said"` نفس الحاجة.
- نصف إحداثي (lat من غير lon) بيترفض، لأن ده غالبًا غلطة كتابة مش اختيار.
- `SystemExit` برسالة واضحة، والـ exit code بيبقى مش صفر، فأي سكربت بيستخدم الأداة يعرف إن فيه مشكلة.

## `air.py` سطر بسطر

### الاستيراد والـ API

```python
import argparse, json, urllib.parse, urllib.request
from datetime import date

AIR_API = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_API = "https://api.open-meteo.com/v1/forecast"
TIMEZONE = "Africa/Cairo"
```

- `date` من `datetime` كخطة بديلة لـ"النهاردة" لو الـ API مرحّجش الوقت الحالي.
- `TIMEZONE` بيتطلب من الاتنين إنهم يرجّعوا الساعات بتوقيت مصر، فالمقارنة بين الساعات والطباعة على نفس الساعة اللي على الحيط.
- `urllib.parse.urlencode` بتبني الـ query string من dict، وده بيمنع أخطاء التجميع اليدوي.

### قراءة السلسلة الزمنية

```python
def hourly_series(lat, lon, past_days=7, forecast_days=2):
    query = urllib.parse.urlencode({...})
    data = fetch_json("{}?{}".format(AIR_API, query))
    hourly = data["hourly"]
    rows = []
    for stamp, pm25, pm10, dust in zip(hourly["time"], hourly["pm2_5"], hourly["pm10"], hourly["dust"]):
        rows.append({"time": stamp,
                     "pm2_5": pm25 if pm25 is not None else 0.0,
                     "pm10": pm10 if pm10 is not None else 0.0,
                     "dust": dust if dust is not None else 0.0})
    return rows
```

- `past_days=7` مع `forecast_days=2` معناها الرد فيه 9 أيام: أسبوع فات ويومين جايين. ده اللي بيسمح بالمقارنة بعدين.
- الـ API بيرجّع 4 lists متوازية، و`zip` بتمشي عليهم مع بعض.
- `if pm25 is not None else 0.0` بتمنع `None` إنه يدخل في أي جمع، لأن `None + رقم` بيرمي `TypeError`.

### المتوسط

```python
def mean(values):
    return sum(values) / len(values) if values else 0.0
```

- `if values` بتختبر إن الـ list مش فاضية، علشان ما نقسمش على صفر.
- الدالة صغيرة وقابلة للاختبار لوحدها، وده اللي بيخلي `cleanest_window` بسيطة بعدها.

### أنضف فترة

```python
def cleanest_window(rows, hours=3, key="pm2_5"):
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
```

- `range(len(rows) - hours + 1)` هي حدود الـ **sliding window**: آخر بلوك ممكن يبدأ عند `len - hours`.
- `rows[start:start + hours]` هي **slicing**: بتاخد بلوك متتالي من غير ما تنسخ الـ list كلها.
- الشرط `<` مش `<=` معناه إن التعادل بيروح لأول بلوك، فالنتيجة ثابتة ومش بتتغير من تشغيل لتشغيل.
- `key="pm2_5"` باراميتر اختياري، فنفس الدالة تشتغل على PM10 أو dust من غير تكرار كود.

### أسوأ ساعة والمقارنة

```python
def worst_hour(rows, key="pm2_5"):
    known = [row for row in rows if row.get(key) is not None]
    if not known:
        return None, None
    worst = max(known, key=lambda row: row[key])
    return worst["time"], worst[key]


def comparison(today_value, baseline_value):
    if baseline_value <= 0:
        return None
    return (today_value - baseline_value) / baseline_value * 100.0
```

- `max(..., key=lambda row: row[key])` بتجيب الـ dict اللي عنده أعلى قيمة، مش أعلى قيمة لوحدها، علشان نعرف الساعة كمان.
- `comparison` بترجع `None` لو الأساس صفر، لأن القسمة على صفر مش نسبة، و`None` بتظهر بعدين كسطر مش مطبوع بدل ما تكسر الطباعة.

### الشمس: `weather_series` و`add_weather`

```python
def weather_series(lat, lon, forecast_days=2):
    query = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon,
        "hourly": "temperature_2m,uv_index",
        "daily": "sunrise,sunset",
        "current": "temperature_2m,uv_index",
        "timezone": TIMEZONE,
        "forecast_days": forecast_days})
    data = fetch_json("{}?{}".format(WEATHER_API, query))
    ...
    return hours, sun, now
```

- `hourly` بيرجّع الحرارة والـ UV لكل ساعة، `daily` بيرجّع الشروق والغروب، و`current` بيرجّع الوقت المحلي الحالي.
- `now` هو اللي منه بنعرف "النهاردة" ومنه بنعرف الساعات اللي لسه جاية، من غير أي كود timezone في البرنامج: الـ API بيرجّع الوقت بتوقيت المكان أصلاً.
- `add_weather` بتحط الحرارة والـ UV على صفوف الهوا بمطابقة الساعة. لو ساعة ناقصة، الـ UV بتفضل `None`، و`sun_ok` بتعتبرها "مش معروفة" مش شمس ناعمة، فمفيش توصية بفتح الشباك على بيانات ناقصة.

### القواعد: `air_ok` و`sun_ok` و`best_block`

```python
def air_ok(row, pm25_max, pm10_max):
    return row["pm2_5"] <= pm25_max and row["pm10"] <= pm10_max

def sun_ok(row, uv_max):
    uv = row.get("uv")
    return uv is not None and uv <= uv_max
```

- الشرط `<=` مش `<`: القيمة اللي على الحد بالظبط بتعدّي، وده أوضح من إن الحد يبقى رقم سري.
- `best_block` بتمشي على كل ساعة، بتمد البلوك لحد أول ساعة مش مناسبة أو لحد طول الفترة، وبتحتفظ بأقل متوسط PM2.5، والتعادل بيروح للأول. نفس فكرة `cleanest_window` بس بشرطين بدل شرط.

### العربي: `ar_number` و`ar_clock` و`window_phrase`

```python
def ar_clock(hour):
    hour = hour % 24
    if hour == 0:   return ar_number(12), "بالليل"
    if hour < 5:    return ar_number(hour), "بعد نص الليل"
    if hour < 12:   return ar_number(hour), "الصبح"
    if hour == 12:  return ar_number(12), "الضهر"
    if hour < 17:   return ar_number(hour - 12), "بعد الضهر"
    return ar_number(hour - 12), "بالليل"
```

- الأرقام بتتحول للهندية (٠١٢٣...) بـ `str.maketrans` مرة واحدة، مش بـ if لكل رقم.
- `window_phrase` بتطلع "من ٤ لـ٦ بعد الضهر": اسم الفترة بيتقال مرة واحدة من أول ساعة، إلا لو الفترة عدّت الضهر أو نص الليل، ساعتها بيتقال مرة لكل طرف ("من ١١ الصبح لـ١ بعد الضهر").

### التوصية: `recommend`

```python
def recommend(rows, length, pm25_max, pm10_max, uv_max, span="day"):
    start, end = best_block(rows, length, pm25_max, pm10_max, uv_max)
    if start is not None:
        ...   # أيوه
    if first_air is None:
        ...   # لأ
    ...       # استنى
```

- التلات نتايج بترتيب: فيه بلوك مناسب → "أيوه"؛ مفيش بلوك بس فيه ساعة هواها تمام → "استنى" والشمس هي المانع؛ مفيش أي ساعة هواها تمام → "لأ".
- `span` بتفرق بين "النهاردة" و"لباقي النهار"، علشان الأداة مينفعش تقول "الهوا وحش النهاردة" لمجرد إن آخر ساعتين وحشين.
- السطر اللي بيطلع كله بالليل مبيذكرش الشمس، لأن "الشمس معتدلة الساعة ١١ بالليل" كلام فارغ.

### الـ CLI والطباعة

```python
today = (now or date.today().isoformat())[:10]
today_rows = [row for row in rows if row["time"].startswith(today)]
earlier = [row for row in rows if row["time"][:10] < today]

whole_day = args.whole_day or not now
if whole_day:
    candidates = today_rows
else:
    current_hour = now[:13] + ":00"
    candidates = [row for row in today_rows if row["time"] >= current_hour]
```

- `today` جاية من الوقت اللي رجّعته الـ API، مش من ساعة الجهاز، لأن الجهاز ممكن يبقى بتوقيت تاني (UTC مثلاً) ويومه يختلف عن يوم القاهرة.
- `startswith(today)` بتختار ساعات النهاردة، و`row["time"][:10] < today` بتختار الأيام اللي قبلها بمقارنة نصية على شكل `YYYY-MM-DD`، وهو شكل بيترتب صح كنص.
- `candidates` هي الساعات اللي التوصية بتحكم عليها: النهاردة كلها مع `--whole-day`، وإلا من الساعة الحالية لآخر اليوم.
- `result` dict واحد بيتطبع JSON أو جدول، فالحسبة مكتوبة مرة واحدة.

```python
    print("A model forecast for a grid cell, not a measurement at your window.")
```

- الجدول بالساعة بقى فيه كمان PM10 والـ UV والحرارة، علشان أي سطر فوق يبقى قابل للفحص بعينك.
- آخر سطرين هما حد الأداة: CAMS موديل على شبكة حوالي 10 كم فحارتك وشباكك على نفس الخلية، والحدود تقديرات مش معيار صحي.

## الـ tests

`test_air.py` بيختبر من غير إنترنت:

- المتوسط، والـ list الفاضية = صفر.
- أنضف فترة: بيلاقي البلوك الأقل، والتعادل بيروح للأول، وسلسلة أقصر من الفترة بترجع `None`، وفترة صفر بترمي `ValueError`.
- أسوأ ساعة، والسلسلة الفاضية.
- المقارنة فوق وتحت الأساس، والأساس صفر بيرجع `None`.
- حدود الهوا والشمس: على الحد بالظبط بيعدّي، وفوقه بيفشل، وساعة من غير قراءة UV مش بتعدّي.
- البلوك المناسب: بيختار الأنضف، بيقطع عند الطول، بيقطع عند الشمس الحارقة، وPM10 لوحده بيوقف البلوك.
- العربي: الأرقام الهندية، وأجزاء اليوم، و"من ٤ لـ٦ بعد الضهر"، والفترة اللي بتعدّي الضهر.
- التوصية: التلات نتايج، والفرق بين "النهاردة" و"لباقي النهار"، والحدود بتيجي من اللي بينادي مش من الكود.

## الفقرة اللي تقولها بصوت عالي

> الهوا في مصر بيتغير جوه اليوم الواحد بشكل كبير، والفرق بين الضهر وتاسعة بالليل ممكن يبقى خمس أضعاف، والناس بتاخد قرار فتح الشبابيك من غير أي معلومة. الأداة دي بتشتغل على الـ 27 محافظة بالاسم — القاهرة هي الافتراضي — وأي نقطة على الأرض بالإحداثيات، وبتقرا PM2.5 وPM10 والتراب كل ساعة من توقعات CAMS عن طريق Open-Meteo، ومعاها الحرارة والـ UV والشروق والغروب من نفس المصدر، وتطلعلك أنضف فترة في اليوم وأوحش ساعة والمتوسط، وتقارن النهاردة بالأسبوع اللي فات، وفي الآخر سطر واحد بالمصري: افتح الشباك دلوقتي، استنى لحد كذا، ولا بلاش. التلات حدود اللي السطر مبني عليها مكتوبة في الكود وبتتغير بفلاج، والأداة بتقول صريح إنها تقديرات مش نصيحة طبية، وإنها توقعات موديل مش قياس على شباكك. وفيها اختبارات من غير إنترنت بتغطي كل ده.
