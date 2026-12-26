"""Private loopback web UI for Android/Termux; Python standard library."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import argparse, json, secrets
from planner import validate, save, calendar, next_events, local_now
from prayer import fetch_month

ROOT=Path(__file__).resolve().parent
TOKEN=secrets.token_urlsafe(32)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--data",type=Path,default=Path.home()/".band-studio"/"planner.json")
    args=p.parse_args()
    path=args.data
    def load():
        return validate(json.loads(path.read_text(encoding="utf-8"))) if path.exists() else {"timezone":"Europe/Istanbul","events":[]}
    class Handler(BaseHTTPRequestHandler):
        def send(self,body,kind,status=200,extra=None):
            if isinstance(body,str): body=body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            if extra: self.send_header(*extra)
            self.end_headers(); self.wfile.write(body)
        def json(self,obj,status=200):
            self.send(json.dumps(obj,ensure_ascii=False),"application/json; charset=utf-8",status)
        def trusted(self):
            return self.headers.get("Host")==f"127.0.0.1:{args.port}"
        def do_GET(self):
            if not self.trusted(): return self.json({"error":"Host rejected"},403)
            try:
                if self.path=="/":
                    return self.send((ROOT/"index.html").read_text(encoding="utf-8").replace("__TOKEN__",TOKEN),"text/html; charset=utf-8")
                if self.path=="/favicon.ico": return self.send(b"","image/x-icon",204)
                data=load()
                if self.path=="/api/state": return self.json({"data":data,"upcoming":next_events(data)})
                if self.path=="/calendar.ics":
                    today=local_now(data["timezone"]).date()
                    return self.send(calendar(data,today),"text/calendar; charset=utf-8",extra=("Content-Disposition",'attachment; filename="band-studio.ics"'))
                self.json({"error":"Not found"},404)
            except Exception as e:
                self.log_error("GET failed: %s: %s",type(e).__name__,str(e))
                self.json({"error":str(e)},500)
        def do_POST(self):
            if not self.trusted() or self.headers.get("X-Band-Token")!=TOKEN or self.headers.get("Content-Type")!="application/json":
                return self.json({"error":"Forbidden"},403)
            if self.path not in ("/api/state","/api/prayer-preview"): return self.json({"error":"Not found"},404)
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=2_000_000: raise ValueError("Invalid request size")
                body=json.loads(self.rfile.read(n))
                if self.path=="/api/prayer-preview":
                    return self.json({"events":fetch_month(body["city"],body["month"],body.get("school",0))})
                data=save(path,body)
                self.json({"data":data,"upcoming":next_events(data)})
            except Exception as e: self.json({"error":str(e)},400)
    with HTTPServer(("127.0.0.1",args.port),Handler) as server:
        print(f"Band Studio: http://127.0.0.1:{args.port}",flush=True)
        server.serve_forever()
if __name__=="__main__": main()
