"""Publish a rolling public prayer-only subscription; never reads private planner data."""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import argparse
from planner import escape, fold, resolve_timezone
from prayer import fetch_month, NAMES

CITY = "Istanbul"
SCHOOL = 0
TZ = "Europe/Istanbul"
DAYS = 90
PAST = 7
EXPECTED = tuple(NAMES.values())

def make_feed(today, fetch=fetch_month):
    start = today - timedelta(days=PAST)
    end = today + timedelta(days=DAYS-1)
    days = [start + timedelta(days=i) for i in range((end-start).days+1)]
    months = sorted({day.strftime("%Y-%m") for day in days})
    table = {}
    for month in months:
        for row in fetch(CITY, month, SCHOOL):
            day = date.fromisoformat(row["date"])
            name = row["title"]
            if not start <= day <= end:
                continue
            key = (day, name)
            if name not in EXPECTED or key in table:
                raise ValueError("Invalid or repeated prayer data")
            value = row["time"]
            if time.fromisoformat(value).strftime("%H:%M") != value:
                raise ValueError("Invalid prayer time")
            table[key] = value
    if set(table) != {(d, n) for d in days for n in EXPECTED}:
        raise ValueError("Incomplete feed; previous publication remains unchanged")
    zone = resolve_timezone(TZ)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Band Studio//Istanbul Prayer Calendar//TR",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:İstanbul Namaz Vakitleri",
             "X-WR-TIMEZONE:Europe/Istanbul", "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D"]
    for day in days:
        for idx, name in enumerate(EXPECTED):
            at = datetime.combine(day, time.fromisoformat(table[(day, name)]), tzinfo=zone).astimezone(timezone.utc)
            end_at = at + timedelta(minutes=1)
            lines += ["BEGIN:VEVENT", f"UID:istanbul-{day.isoformat()}-{idx}@band-studio",
                      f"DTSTAMP:{stamp}", f"DTSTART:{at:%Y%m%dT%H%M%SZ}", f"DTEND:{end_at:%Y%m%dT%H%M%SZ}",
                      f"SUMMARY:{escape(name)}", "DESCRIPTION:İstanbul · AlAdhan yöntem 13 · standart ikindi. Resmî Diyanet takvimi değildir.",
                      "TRANSP:TRANSPARENT"]
            if name != "Güneş":
                lines += ["BEGIN:VALARM", "TRIGGER:PT0M", "ACTION:DISPLAY", f"DESCRIPTION:{escape(name)} vakti", "END:VALARM"]
            lines += ["END:VEVENT"]
    lines += ["END:VCALENDAR"]
    return "\r\n".join(map(fold, lines))+"\r\n"

def publish(path, today, fetch=fetch_month):
    content = make_feed(today, fetch)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(content.encode("utf-8"))
    tmp.replace(path)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("feeds/istanbul.ics"))
    args = parser.parse_args()
    today = datetime.now(resolve_timezone(TZ)).date()
    publish(args.out, today)
    print(f"Published {PAST+DAYS} days, {(PAST+DAYS)*len(EXPECTED)} entries: {args.out}")

if __name__ == "__main__":
    main()
