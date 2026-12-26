"""Exercise the actual HTTP server with no IANA tzdata, like minimal Termux."""
import json
import os
import re
import socket
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from urllib.error import HTTPError

class ServerTests(unittest.TestCase):
    def test_empty_state_and_calendar_without_tzdata(self):
        with TemporaryDirectory() as tmp:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0))
                port=sock.getsockname()[1]
            env=dict(os.environ,PYTHONTZPATH="")
            env.pop("PREFIX",None)
            server=Path(__file__).with_name("server.py")
            process=subprocess.Popen([sys.executable,"-S",str(server),"--port",str(port),"--data",str(Path(tmp)/"state.json")],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                self.assertIn(b"Band Studio",process.stdout.readline())
                base=f"http://127.0.0.1:{port}"
                with urlopen(base,timeout=5) as response:
                    page=response.read().decode()
                token=re.search(r'token="([^"]+)"',page)[1]
                with urlopen(base+"/api/state",timeout=5) as response:
                    self.assertEqual(response.status,200)
                    self.assertEqual(json.load(response)["upcoming"],[])
                body=json.dumps({"timezone":"Europe/Istanbul","events":[{"kind":"task","title":"Test","time":"12:00"}]}).encode()
                req=Request(base+"/api/state",data=body,headers={"Content-Type":"application/json","X-Band-Token":token})
                with urlopen(req,timeout=5) as response:
                    self.assertEqual(json.load(response)["data"]["events"][0]["title"],"Test")
                with urlopen(base+"/calendar.ics",timeout=5) as response:
                    self.assertIn(b"SUMMARY:Test",response.read())
                with urlopen(base+"/favicon.ico",timeout=5) as response:
                    self.assertEqual(response.status,204)
                with self.assertRaises(HTTPError) as error:
                    urlopen(Request(base+"/api/state",data=body,headers={"Content-Type":"application/json"}),timeout=5)
                self.assertEqual(error.exception.code,403)
                error.exception.close()
            finally:
                process.terminate()
                try:
                    process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
