"""Phone-side scheduling core; no BLE writes or device installation."""
from datetime import datetime, timedelta
import json
from pathlib import Path

def upcoming(data, now):
    events = []
    for day in (now.date(), now.date()+timedelta(days=1)):
        for item in data.get("events", []):
            if item.get("done", False):
                continue
            if item.get("date") and item["date"] != day.isoformat():
                continue
            if "weekdays" in item and day.weekday() not in item["weekdays"]:
                continue
            if item.get("kind") == "prayer" and not item.get("date"):
                continue
            hour, minute = map(int, item["time"].split(":"))
            at = datetime.combine(day, datetime.min.time(), tzinfo=now.tzinfo).replace(hour=hour, minute=minute)
            if at >= now:
                events.append({"at":at.isoformat(),"title":item["title"],"kind":item["kind"],"minutes":int((at-now).total_seconds()//60)})
    return sorted(events,key=lambda e:e["at"])

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("schedule",type=Path)
    a=p.parse_args()
    print(json.dumps(upcoming(json.loads(a.schedule.read_text(encoding="utf-8")),datetime.now().astimezone()),ensure_ascii=False,indent=2))
