import unittest
from prayer import parse_month,NAMES
class PrayerTests(unittest.TestCase):
    def payload(self):
        return {"code":200,"data":[{"date":{"gregorian":{"date":f"{d:02}-02-2027"}},"meta":{"timezone":"Europe/Istanbul","method":{"id":13}},"timings":{key:"12:30 (+03)" for key in NAMES}} for d in range(1,29)]}
    def test_month(self):
        rows=parse_month(self.payload(),2027,2,"İstanbul",0)
        self.assertEqual(len(rows),168)
        self.assertEqual(rows[0]["title"],"İmsak")
        self.assertEqual(rows[-1]["date"],"2027-02-28")
        self.assertIn("AlAdhan",rows[0]["source"])
    def test_incomplete(self):
        payload=self.payload()
        payload["data"].pop()
        with self.assertRaises(ValueError): parse_month(payload,2027,2,"İstanbul",0)
    def test_wrong_timezone(self):
        payload=self.payload()
        payload["data"][0]["meta"]["timezone"]="UTC"
        with self.assertRaises(ValueError): parse_month(payload,2027,2,"İstanbul",0)
