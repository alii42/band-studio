import argparse
import hashlib
import json
import struct
from pathlib import Path


def audit(p: Path) -> dict:
    b = p.read_bytes()
    issues = []
    if len(b) < 128:
        issues.append("truncated header")
    if b[:4] != bytes.fromhex("5aa53412"):
        issues.append("unexpected magic")
    ident = b[40:49].decode("ascii", errors="replace")
    if len(ident) != 9 or not ident.isascii() or not ident.isdigit():
        issues.append("invalid ID")
    off = struct.unpack_from("<I", b, 32)[0] if len(b) >= 36 else None
    preview = None
    if off is None or off < 128 or off + 12 > len(b):
        issues.append("preview pointer out of bounds")
    else:
        w, h, n = struct.unpack_from("<HHI", b, off + 4)
        preview = dict(offset=off, width=w, height=h, payload_length=n)
        if (w, h) != (122, 310):
            issues.append("unexpected preview dimensions")
        if n == 0 or off + 12 + n > len(b):
            issues.append("preview payload out of bounds")
    return dict(
        file=str(p),
        size=len(b),
        sha256=hashlib.sha256(b).hexdigest(),
        id=ident,
        preview=preview,
        issues=issues,
        installation_approved=False,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args()
    reports = [audit(p) for p in args.files]
    ids = [r["id"] for r in reports]
    for r in reports:
        if ids.count(r["id"]) > 1:
            r["issues"].append("duplicate ID in collection")
    print(json.dumps(reports, indent=2))
    raise SystemExit(int(any(r["issues"] for r in reports)))
