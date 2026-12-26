from __future__ import annotations

import argparse
import hashlib
import json
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageStat

from band_studio.config import (
    DEVICE_TYPE,
    PREVIEW_H,
    PREVIEW_W,
    REPO_ROOT,
    SCREEN_H,
    SCREEN_W,
    compute_embedded_id,
)

ANALOG_IMAGE_ATTRS = (
    "HourHand_ImageName",
    "MinuteHand_Image",
    "SecondHand_Image",
    "Background_ImageName",
)


def verify_source_project(proto_dir: Path) -> dict[str, Any]:
    """Offline source checks (usable on Linux, Windows, and Termux without compile.exe)."""
    root = ET.parse(proto_dir / "studio.fprj").getroot()
    assert root.attrib["DeviceType"] == DEVICE_TYPE, f"Unexpected DeviceType: {root.attrib.get('DeviceType')}"

    preview_size = Image.open(proto_dir / "images/preview.png").size
    bg_size = Image.open(proto_dir / "images/bg.png").size
    assert preview_size == (PREVIEW_W, PREVIEW_H), f"Unexpected preview size: {preview_size}"
    assert bg_size == (SCREEN_W, SCREEN_H), f"Unexpected bg size: {bg_size}"

    referenced_assets: list[str] = []
    for widget in root.iter("Widget"):
        names = list(
            filter(
                None,
                (widget.get("BitmapList") or widget.get("Bitmap") or "").split("|")
                + [widget.get(k) for k in ANALOG_IMAGE_ATTRS],
            )
        )
        for n in names:
            assert (proto_dir / "images" / n).is_file(), f"Missing widget asset: {n}"
            referenced_assets.append(n)

        x, y, w, h = (int(widget.get(k)) for k in ("X", "Y", "Width", "Height"))
        if widget.get("Shape") == "32":
            total = w * int(widget.get("Digits"))
            assert x - total // 2 >= 0 and x + (total + 1) // 2 <= SCREEN_W, (
                widget.get("Name"),
                x,
                total,
            )
        else:
            assert x >= 0 and x + w <= SCREEN_W, (widget.get("Name"), x, w)
        assert y >= 0 and y + h <= SCREEN_H, (widget.get("Name"), y, h)

    return {
        "project_id": int(root.get("Id")),
        "embedded_id": compute_embedded_id(int(root.get("Id"))),
        "referenced_asset_count": len(referenced_assets),
        "shape32_count": sum(1 for w in root.iter("Widget") if w.get("Shape") == "32"),
        "analog_hand_count": sum(
            1
            for w in root.iter("Widget")
            if w.get("Shape") == "27"
            for k in ("HourHand_ImageName", "MinuteHand_Image", "SecondHand_Image")
            if w.get(k)
        ),
    }


def verify_compiled_roundtrip(
    proto_dir: Path,
    decoder_exe: Path,
    audit_script: Path = REPO_ROOT / "scripts" / "audit_binary.py",
) -> dict[str, Any]:
    """Full V8 verification: ID patch, binary audit, UnpackMiColorFace roundtrip, MAE <= 8."""
    proto_dir = proto_dir.resolve()
    src_info = verify_source_project(proto_dir)
    ident = src_info["embedded_id"]

    face_file = next((proto_dir / "output").glob("*.face"))
    original = face_file.read_bytes()
    assert original[:4] == bytes.fromhex("5aa53412"), "Unexpected .face magic"
    face_file.write_bytes(original[:40] + ident.encode("ascii") + original[49:])

    subprocess.run([sys.executable, str(audit_script), str(face_file)], check=True)

    dest = proto_dir / "roundtrip"
    dest.mkdir(exist_ok=True)
    min_pngs = 2 + 10 * src_info["shape32_count"] + src_info["analog_hand_count"]

    try:
        bfile = dest / f"{face_file.stem}.bin"
        bfile.write_bytes(face_file.read_bytes())
        r = subprocess.run(
            [str(decoder_exe.resolve()), str(bfile)],
            input=b"\n",
            capture_output=True,
            timeout=30,
            cwd=dest,
        )
        log = (r.stdout + r.stderr).decode(errors="replace")
        decoded_all = list(dest.rglob("*.png"))
        ok = (
            r.returncode == 0
            and len(decoded_all) >= min_pngs
            and "Exception" not in log
            and "processing err" not in log
            and "Got unexcepted" not in log
        )
    except subprocess.TimeoutExpired:
        log = "TIMEOUT"
        decoded_all = []
        ok = False

    print(log)
    candidates = [q for q in decoded_all if Image.open(q).size == (PREVIEW_W, PREVIEW_H)]
    assert candidates, "Decoded preview missing"

    reference = Image.open(proto_dir / "images/preview.png").convert("RGB")
    scores = [
        (
            sum(ImageStat.Stat(ImageChops.difference(reference, Image.open(q).convert("RGB"))).mean) / 3,
            str(q),
        )
        for q in candidates
    ]
    best = min(scores)

    decoded_non_preview = [q for q in decoded_all if q.name != "preview.png"]
    expected = Counter(
        Image.open(q).size for q in (proto_dir / "images").glob("*.png") if q.name != "preview.png"
    )
    actual = Counter(Image.open(q).size for q in decoded_non_preview)
    missing = expected - actual
    print("ASSET_DIMENSIONS", dict(expected), dict(actual), "MISSING", dict(missing))
    ok = ok and not missing

    print("PREVIEW_RGB_MAE", best)
    ok = ok and best[0] <= 8.0

    b = face_file.read_bytes()
    off = struct.unpack_from("<I", b, 32)[0]
    assert off + 12 <= len(b)
    w, h, n = struct.unpack_from("<HHI", b, off + 4)
    print(
        "PREVIEW",
        json.dumps(
            dict(
                offset=off,
                width=w,
                height=h,
                length=n,
                remaining=len(b) - off - 12,
                header=b[off : off + 32].hex(),
            )
        ),
    )
    assert off + 12 + n <= len(b)
    assert (w, h) == (PREVIEW_W, PREVIEW_H)

    (dest / "unpack.log").write_text(log, encoding="utf-8")
    report = {
        "file": face_file.name,
        "bytes": face_file.stat().st_size,
        "sha256": hashlib.sha256(b).hexdigest(),
        "embedded_id": ident,
        "decoded_png_count": len(decoded_all),
        "preview_rgb_mae": round(best[0], 4),
        "source_checks": True,
        "roundtrip": ok,
        "device_test": False,
        "installation_approved": False,
    }
    (proto_dir / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not ok:
        raise SystemExit("Roundtrip validation failed")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify Band Studio V8 watchface")
    ap.add_argument("--proto", type=Path, default=Path("prototype"))
    ap.add_argument("--decoder-exe", type=Path, default=None, help="Path to UnpackMiColorFace.exe")
    ap.add_argument("--source-only", action="store_true", help="Run offline source/XML/bounds checks only")
    args = ap.parse_args()

    if args.source_only or args.decoder_exe is None:
        info = verify_source_project(args.proto)
        print(json.dumps(info, indent=2))
    else:
        verify_compiled_roundtrip(args.proto, args.decoder_exe)


if __name__ == "__main__":
    main()
