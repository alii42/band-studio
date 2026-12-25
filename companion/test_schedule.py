import unittest
from datetime import datetime, timezone
from schedule import upcoming

class ScheduleTests(unittest.TestCase):
    def test_mixed(self):
        now=datetime(2026,12,25,12,0,tzinfo=timezone.utc)
        data={"events":[
            {"kind":"prayer","title":"Ikindi","date":"2026-12-25","time":"15:00"},
            {"kind":"lesson","title":"Kelam","weekdays":[4],"time":"13:00"},
            {"kind":"task","title":"Done","time":"14:00","done":True},
            {"kind":"prayer","title":"Undated","time":"16:00"}]}
        result=upcoming(data,now)
        self.assertEqual([e["title"] for e in result],["Kelam","Ikindi"])
        self.assertEqual(result[0]["minutes"],60)

if __name__=="__main__":
    unittest.main()
