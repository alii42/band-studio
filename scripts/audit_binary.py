import argparse, hashlib, json, struct
from pathlib import Path
def audit(p):
    b=p.read_bytes()
    issues=[]
    if len(b)<128: issues.append("truncated header")
    if b[:4]!=bytes.fromhex("5aa53412"): issues.append("unexpected magic")
    ident=b[40:49].decode("ascii",errors="replace")
    if len(ident)!=9 or not ident.isascii() or not ident.isdigit(): issues.append("invalid ID")
    declared=struct.unpack_from("<I",b,32)[0] if len(b)>=36 else None
    if declared!=len(b): issues.append("observed length field mismatch")
    return dict(file=str(p),size=len(b),sha256=hashlib.sha256(b).hexdigest(),id=ident,observed_length=declared,issues=issues,installation_approved=False)
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("files",nargs="+",type=Path)
    args=ap.parse_args()
    reports=[audit(p) for p in args.files]
    ids=[r["id"] for r in reports]
    for r in reports:
        if ids.count(r["id"])>1:r["issues"].append("duplicate ID in collection")
    print(json.dumps(reports,indent=2))
    raise SystemExit(int(any(r["issues"] for r in reports)))
