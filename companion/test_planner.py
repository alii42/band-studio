import unittest
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfoNotFoundError
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from planner import validate,calendar,next_events,save,resolve_timezone

class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.data={"events":[{"id":"a","kind":"prayer","title":"Öğle","date":"2026-12-26","time":"12:30"},{"id":"b","kind":"lesson","title":"Kelâm; ders","weekdays":[5],"time":"10:00","alarm":15},{"id":"c","kind":"task","title":"Bitti","time":"14:00","done":True}]}
    def test_calendar_timezone_alarm_escape(self):
        s=calendar(self.data,date(2026,12,26),2)
        self.assertIn("DTSTART:20261226T093000Z",s)
        self.assertIn("TRIGGER:-PT15M",s)
        self.assertIn("Kelâm\\; ders",s)
        self.assertNotIn("Bitti",s)
        self.assertEqual(s.count("BEGIN:VEVENT"),2)
    def test_upcoming(self):
        rows=next_events(self.data,datetime(2026,12,26,11,tzinfo=timezone(timedelta(hours=3))))
        self.assertEqual(rows[0]["title"],"Öğle")
        self.assertEqual(rows[0]["minutes"],90)
    def test_invalid_prayer(self):
        self.data["events"][0].pop("date")
        with self.assertRaises(ValueError): validate(self.data)
    def test_save_and_identity(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"state.json"
            self.assertEqual(save(p,self.data),validate(self.data))
            self.assertTrue(p.exists())
    def test_invalid_time(self):
        self.data["events"][0]["time"]="25:30"
        with self.assertRaises(ValueError): validate(self.data)
    def test_duplicate_id(self):
        self.data["events"][1]["id"]="a"
        with self.assertRaises(ValueError): validate(self.data)
    def test_long_lines_fold_utf8(self):
        self.data["events"][1]["title"]="ş"*100
        self.assertTrue(all(len(x.encode())<=75 for x in calendar(self.data,date(2026,12,26),1).splitlines()))

    def test_missing_tzdata_istanbul(self):
        with patch("planner.ZoneInfo",side_effect=ZoneInfoNotFoundError("missing")), patch.dict("os.environ",{},clear=True):
            self.assertEqual(resolve_timezone("Europe/Istanbul").utcoffset(None).total_seconds(),10800)
            self.assertIn("DTSTART:20261226T093000Z",calendar(self.data,date(2026,12,26),2))
            self.assertEqual(next_events({"events":[]}),[])
            with self.assertRaises(ValueError):
                resolve_timezone("America/New_York")
            with self.assertRaises(ValueError):
                calendar(self.data,date(2010,1,1),2)
