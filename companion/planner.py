"""Local planner; no BLE access, no invented prayer times."""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import json
import os
import uuid

PRAYERS = ("İmsak", "Güneş", "Öğle", "İkindi", "Akşam", "Yatsı")
KINDS = ("prayer", "task", "lesson", "reminder")

def resolve_timezone(key):
    """Prefer IANA data; recover on Android installs without Python tzdata."""
    try:
        return ZoneInfo(key)
    except ZoneInfoNotFoundError:
        if key != "Europe/Istanbul":
            raise ValueError("Saat dilimi verisi eksik. python -m pip install tzdata")
        prefix = os.environ.get("PREFIX")
        if prefix:
            try:
                with (Path(prefix) / "share/zoneinfo/Europe/Istanbul").open("rb") as f:
                    return ZoneInfo.from_file(f, key=key)
            except (OSError, ValueError):
                pass
        # Turkey has used UTC+03 year-round since 2016.
        # Fixed-offset fallback is only used for modern schedules.
        return timezone(timedelta(hours=3), "Europe/Istanbul")

def local_now(key="Europe/Istanbul"):
    return datetime.now(resolve_timezone(key))

def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        raise ValueError("events listesi gerekli")
    if len(data["events"]) > 5000:
        raise ValueError("En fazla 5000 kayıt")
    tz = data.get("timezone", "Europe/Istanbul")
    if not isinstance(tz, str):
        raise ValueError("Saat dilimi geçersiz")
    zone=resolve_timezone(tz)
    out, ids = [], set()
    for item in data["events"]:
        if not isinstance(item, dict):
            raise ValueError("Kayıt nesne olmalı")
        kind, title = item.get("kind"), item.get("title")
        if kind not in KINDS or not isinstance(title, str) or not title.strip() or len(title) > 200:
            raise ValueError("Tür veya başlık geçersiz")
        t = item.get("time", "")
        if not isinstance(t,str) or len(t)!=5 or time.fromisoformat(t).strftime("%H:%M")!=t:
            raise ValueError("Saat SS:DD biçiminde olmalı")
        day = item.get("date")
        if day and (not isinstance(day,str) or date.fromisoformat(day).isoformat()!=day):
            raise ValueError("Tarih YYYY-AA-GG olmalı")
        if day and isinstance(zone, timezone) and date.fromisoformat(day)<date(2017,1,1):
            raise ValueError("2017 öncesi tarih için IANA saat dilimi verisi gerekli (tzdata)")
        weekdays = item.get("weekdays")
        if weekdays is not None and (not isinstance(weekdays,list) or not weekdays or any(type(d) is not int or d not in range(7) for d in weekdays)):
            raise ValueError("Haftanın günleri geçersiz")
        if day and weekdays is not None:
            raise ValueError("Tarih ve haftalık tekrar birlikte kullanılamaz")
        if kind=="prayer" and (not day or title not in PRAYERS):
            raise ValueError("Namaz vakti için tarih ve geçerli vakit adı gerekli")
        alarm=item.get("alarm",0)
        if type(alarm) is not int or not 0<=alarm<=1440:
            raise ValueError("Hatırlatma 0–1440 dakika olmalı")
        done=item.get("done",False)
        if type(done) is not bool:
            raise ValueError("Tamamlanma durumu geçersiz")
        ident=item.get("id") or uuid.uuid4().hex
        if not isinstance(ident,str) or len(ident)>100 or not ident.isascii() or not ident.replace("-","").replace("_","").isalnum() or ident in ids:
            raise ValueError("Geçersiz veya yinelenen kayıt kimliği")
        ids.add(ident)
        row=dict(id=ident,kind=kind,title=title.strip(),time=t,alarm=alarm,done=done)
        if "source" in item:
            source=item["source"]
            if not isinstance(source,str) or len(source)>200: raise ValueError("Kaynak geçersiz")
            row["source"]=source
        if day: row["date"]=day
        if weekdays is not None: row["weekdays"]=sorted(set(weekdays))
        out.append(row)
    return dict(timezone=tz,events=out)

def occurrences(data, start, days=31):
    data=validate(data)
    tz=resolve_timezone(data["timezone"])
    if isinstance(tz, timezone) and start<date(2017,1,1):
        raise ValueError("2017 öncesi takvim için tzdata gerekli")
    for i in range(days):
        day=start+timedelta(days=i)
        for item in data["events"]:
            if item["done"] or (item.get("date") and item["date"]!=day.isoformat()) or ("weekdays" in item and day.weekday() not in item["weekdays"]):
                continue
            at=datetime.combine(day,time.fromisoformat(item["time"]),tzinfo=tz)
            yield at,item

def next_events(data, now=None):
    tz=resolve_timezone(data.get("timezone","Europe/Istanbul"))
    now=now.astimezone(tz) if now else datetime.now(tz)
    items=sorted(occurrences(data,now.date(),31),key=lambda pair:pair[0])
    return [dict(at=at.isoformat(),title=item["title"],kind=item["kind"],minutes=max(0,int((at-now).total_seconds()//60))) for at,item in items if at>=now]

def escape(v):
    return v.replace("\\","\\\\").replace("\r\n","\\n").replace("\n","\\n").replace("\r","\\n").replace(";","\\;").replace(",","\\,")

def fold(line):
    chunks=[]
    part=""
    for char in line:
        if len((part+char).encode())>75:
            chunks.append(part); part=" "
        part+=char
    chunks.append(part)
    return "\r\n".join(chunks)

def calendar(data,start,days=31):
    if not 1<=days<=366: raise ValueError("Takvim süresi 1–366 gün")
    data=validate(data)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Band Studio//Companion//TR","CALSCALE:GREGORIAN"]
    for at,item in sorted(occurrences(data,start,days),key=lambda p:p[0]):
        utc=at.astimezone(timezone.utc)
        fmt=lambda d:d.strftime("%Y%m%dT%H%M%SZ")
        lines.extend(["BEGIN:VEVENT",f"UID:{item['id']}-{at.date().isoformat()}@band-studio.local",f"DTSTAMP:{stamp}",f"DTSTART:{fmt(utc)}",f"DTEND:{fmt(utc+timedelta(minutes=1))}",f"SUMMARY:{escape(item['title'])}",f"DESCRIPTION:{escape(item.get('source','Band Studio'))}","BEGIN:VALARM",f"TRIGGER:-PT{item['alarm']}M" if item["alarm"] else "TRIGGER:PT0M","ACTION:DISPLAY",f"DESCRIPTION:{escape(item['title'])}","END:VALARM","END:VEVENT"])
    lines.append("END:VCALENDAR")
    return "\r\n".join(map(fold,lines))+"\r\n"

def save(path,data):
    data=validate(data)
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    temp.replace(path)
    return data
