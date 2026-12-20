# شرح بالعامية المصرية

## المشكلة ببساطة

الهوا في مصر بيتغير كتير جوه اليوم الواحد. الزحمة بتبدأ بالليل، وعاصفة ترابية بترفع PM10 كام ساعة، والفرق بين الضهر وتاسعة بالليل ممكن يبقى خمس أضعاف. اللي عنده حساسية، أو أم عندها عربية طفل، أو حد عايز يفتح الشبابيك وينشف غسيل، كلهم بياخدوا نفس القرار من غير معلومة: دلوقتي ولا بعدين؟

تطبيقات الجو بتوريك الحرارة والريح، ونادرًا الجزيئات، ولو ورّتك بتبقى رقم واحد لليوم كله. الأداة دي بتوريك **شكل اليوم** وبتسمّي أنضف فترة فيه.

## من فين الأرقام

من [Open-Meteo air quality API](https://open-meteo.com/en/docs/air-quality-api)، اللي بيقدّم توقعات **CAMS** العالمية: `pm2_5` و`pm10` و`dust` كل ساعة، بالميكروجرام لكل متر مكعب. مجاني ومش محتاج key.

ملحوظة مهمة: يوم 14 ديسمبر 2026 الـ API رجّع أصفار في كل ساعات التوقع لكل من القاهرة وبرلين، يعني المصدر كان واقع مش الهوا نضيف. الأداة ساعتها كانت هتقول "الهوا ممتاز". ده أخطر شكل فشل في أي أداة بتعتمد على مصدر واحد، وعلشان كده الـ README بيقول الأرقام جاية من فين.

## ليه مفيش تصنيف "آمن" و"غير آمن"

الأداة بتطبع التركيز والمقارنة، ومش بتحوّلهم لحكم صحي. الحدود حاجة حقيقية: إرشادات منظمة الصحة العالمية للهوا فيها guideline values وinterim targets للجزيئات دي بالظبط، وهي المكان الصح تقرا فيه. بس رقم يتحط في الكود من غير مصدر يتقرا يخلي الأداة تبان أضمن من الحقيقة، فالرقم مش موجود.

اللي الأداة بتديه هو الحاجة اللي الحدود مش بتديها: شكل اليوم، وهل النهاردة أحسن ولا أوحش من الأيام اللي حواليه.

## الحسبة (قبل الكود)

```
متوسط اليوم = مجموع قراءات الساعة ÷ عدد الساعات
أنضف فترة = أطول بلوك متتالي من N ساعة بأقل متوسط
المقارنة = (النهاردة - متوسط الأيام اللي فاتت) ÷ متوسط الأيام اللي فاتت × 100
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

API = "https://air-quality-api.open-meteo.com/v1/air-quality"
```

- `date` من `datetime` علشان نعرف "النهاردة" من غير أي مكتبة خارجية.
- `urllib.parse.urlencode` بتبني الـ query string من dict، وده بيمنع أخطاء التجميع اليدوي.

### قراءة السلسلة الزمنية

```python
def hourly_series(lat, lon, past_days=7, forecast_days=2):
    query = urllib.parse.urlencode({...})
    data = fetch_json("{}?{}".format(API, query))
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
        return None, 0.0
    best_index = 0
    best_value = None
    for start in range(len(rows) - hours + 1):
        block = mean([row[key] for row in rows[start:start + hours]])
        if best_value is None or block < best_value:
            best_index, best_value = start, block
    return rows[best_index]["time"], best_value
```

- `range(len(rows) - hours + 1)` هي حدود الـ **sliding window**: آخر بلوك ممكن يبدأ عند `len - hours`.
- `rows[start:start + hours]` هي **slicing**: بتاخد بلوك متتالي من غير ما تنسخ الـ list كلها.
- الشرط `<` مش `<=` معناه إن التعادل بيروح لأول بلوك، فالنتيجة ثابتة ومش بتتغير من تشغيل لتشغيل.
- `key="pm2_5"` باراميتر اختياري، فنفس الدالة تشتغل على PM10 أو dust من غير تكرار كود.

### أسوأ ساعة والمقارنة

```python
def worst_hour(rows, key="pm2_5"):
    if not rows:
        return None, 0.0
    worst = max(rows, key=lambda row: row[key])
    return worst["time"], worst[key]


def comparison(today_value, baseline_value):
    if baseline_value <= 0:
        return None
    return (today_value - baseline_value) / baseline_value * 100.0
```

- `max(..., key=lambda row: row[key])` بتجيب الـ dict اللي عنده أعلى قيمة، مش أعلى قيمة لوحدها، علشان نعرف الساعة كمان.
- `comparison` بترجع `None` لو الأساس صفر، لأن القسمة على صفر مش نسبة، و`None` بتظهر بعدين كسطر مش مطبوع بدل ما تكسر الطباعة.

### الـ CLI والطباعة

```python
today = date.today().isoformat()
today_rows = [row for row in rows if row["time"].startswith(today)]
earlier = [row for row in rows if row["time"][:10] < today]
```

- `startswith(today)` بتختار ساعات النهاردة، و`row["time"][:10] < today` بتختار الأيام اللي قبلها بمقارنة نصية على شكل `YYYY-MM-DD`، وهو شكل بيترتب صح كنص.
- `result` dict واحد بيتطبع JSON أو جدول، فالحسبة مكتوبة مرة واحدة.

```python
    print("A model forecast for a grid cell, not a measurement at your window.")
```

- السطر الأخير هو حد الأداة: CAMS موديل على شبكة حوالي 10 كم، فحارتك وشباكك على نفس الخلية.

## الـ tests

`test_air.py` بيختبر من غير إنترنت:

- المتوسط، والـ list الفاضية = صفر.
- أنضف فترة: بيلاقي البلوك الأقل، والتعادل بيروح للأول، وسلسلة أقصر من الفترة بترجع `None`، وفترة صفر بترمي `ValueError`.
- أسوأ ساعة، والسلسلة الفاضية.
- المقارنة فوق وتحت الأساس، والأساس صفر بيرجع `None`.

## الفقرة اللي تقولها بصوت عالي

> الهوا في مصر بيتغير جوه اليوم الواحد بشكل كبير، والفرق بين الضهر وتاسعة بالليل ممكن يبقى خمس أضعاف، والناس بتاخد قرار فتح الشبابيك من غير أي معلومة. الأداة دي بتشتغل على الـ 27 محافظة بالاسم — القاهرة هي الافتراضي — وأي نقطة على الأرض بالإحداثيات، وبتقرا PM2.5 وPM10 والتراب كل ساعة من توقعات CAMS عن طريق Open-Meteo، وتطلعلك أنضف فترة في اليوم وأوحش ساعة والمتوسط، وتقارن النهاردة بالأسبوع اللي فات. وفيها اختبارات من غير إنترنت، والأداة بتقول صريح إنها توقعات موديل مش قياس على شباكك، وبتدي الأرقام من غير ما تدّعي إنها بتحدد حد آمن من غير مصدر.
