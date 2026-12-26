import calendar
import tempfile
import unittest
from datetime import date
from pathlib import Path
from prayer_feed import make_feed, publish, EXPECTED, DAYS, PAST

def sample(city, month, school):
    y, m = map(int, month.split("-"))
    return [{"date":date(y,m,d).isoformat(),"title":name,"time":f"{6+idx*2:02}:00"} for d in range(1,calendar.monthrange(y,m)[1]+1) for idx,name in enumerate(EXPECTED)]

class FeedTests(unittest.TestCase):
    def test_rolling_feed_year_boundary(self):
        s=make_feed(date(2026,12,26), sample)
        self.assertEqual(s.count("BEGIN:VEVENT"), (DAYS+PAST)*6)
        self.assertEqual(s.count("BEGIN:VALARM"), (DAYS+PAST)*5)
        self.assertIn("DTSTART:20261226T030000Z", s)
        self.assertIn("UID:istanbul-2026-12-26-0@band-studio",s)
        self.assertIn("UID:istanbul-2027-03-25-5@band-studio",s)
        self.assertNotIn("UID:istanbul-2027-03-26",s)
        self.assertTrue(all(len(x.encode("utf8"))<=75 for x in s.splitlines()))
    def test_stable_uids(self):
        a=make_feed(date(2026,12,26),sample)
        b=make_feed(date(2026,12,27),sample)
        uid="UID:istanbul-2026-12-26-0@band-studio"
        self.assertIn(uid,a)
        self.assertIn(uid,b)
    def test_failed_update_preserves_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"feed.ics"
            publish(p,date(2026,12,26),sample)
            old=p.read_bytes()
            with self.assertRaises(ValueError):
                publish(p,date(2026,12,27),lambda *a: [])
            self.assertEqual(old,p.read_bytes())
