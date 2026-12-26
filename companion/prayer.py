"""Optional AlAdhan calculated monthly times (not official Diyanet timetable)."""
import calendar
import json
import re
from datetime import date, datetime
from urllib.parse import urlencode
from urllib.request import urlopen, Request

NAMES={"Fajr":"İmsak","Sunrise":"Güneş","Dhuhr":"Öğle","Asr":"İkindi","Maghrib":"Akşam","Isha":"Yatsı"}

def parse_month(payload,year,month,city,school):
    if payload.get("code")!=200 or not isinstance(payload.get("data"),list):
        raise ValueError("Vakit servisi geçerli veri döndürmedi")
    rows=payload["data"]
    expected=calendar.monthrange(year,month)[1]
    if len(rows)!=expected: raise ValueError("Eksik aylık takvim")
    seen=set(); result=[]
    for row in rows:
        day=datetime.strptime(row["date"]["gregorian"]["date"],"%d-%m-%Y").date()
        if (day.year,day.month)!=(year,month) or day in seen:
            raise ValueError("Takvim tarihi geçersiz veya çift")
        seen.add(day)
        meta=row["meta"]
        if meta.get("timezone")!="Europe/Istanbul" or meta["method"]["id"]!=13:
            raise ValueError("Saat dilimi veya hesaplama yöntemi hatalı")
        for name,title in NAMES.items():
            value=row["timings"][name]
            match=re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)(?:\s+\([^()]+\))?",value)
            if not match: raise ValueError("Geçersiz vakit")
            result.append(dict(kind="prayer",title=title,date=day.isoformat(),time=match[1]+":"+match[2],alarm=0,source=f"AlAdhan hesaplama · {city} · yöntem 13 · ikindi {school}"))
    return result

def fetch_month(city,month,school=0):
    if not isinstance(city,str) or not city.strip() or len(city)>80 or not all(c.isalpha() or c in " -'" for c in city):
        raise ValueError("İl/şehir adı geçersiz")
    if type(school) is not int or school not in (0,1): raise ValueError("İkindi yöntemi geçersiz")
    if not isinstance(month,str) or not re.fullmatch(r"\d{4}-\d{2}",month):
        raise ValueError("Ay YYYY-AA biçiminde olmalı")
    year,mon=map(int,month.split("-"))
    date(year,mon,1)
    query=urlencode(dict(city=city.strip(),country="Turkey",method=13,school=school,timezonestring="Europe/Istanbul"))
    url=f"https://api.aladhan.com/v1/calendarByCity/{year}/{mon}?{query}"
    with urlopen(Request(url,headers={"Accept":"application/json","User-Agent":"BandStudio/1.0"}),timeout=15) as resp:
        raw=resp.read(2_000_001)
    if len(raw)>2_000_000: raise ValueError("Vakit yanıtı çok büyük")
    return parse_month(json.loads(raw),year,mon,city.strip(),school)
