from __future__ import annotations

import argparse
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from band_studio.config import (
    DEFAULT_DESIGNS_PATH,
    DEVICE_TYPE,
    PREVIEW_H,
    PREVIEW_W,
    SCREEN_H,
    SCREEN_W,
    get_face_spec,
    load_font,
)


def _draw_background(face: dict[str, Any]) -> Image.Image:
    name = face["name"]
    base = face["background"]
    accent = face["accent"]
    bg = Image.new("RGBA", (SCREEN_W, SCREEN_H), base)
    d = ImageDraw.Draw(bg)

    if name == "Orbit":
        for k in range(4):
            d.ellipse(
                (12 + k * 5, 58 + k * 5, 180 - k * 5, 252 - k * 5),
                outline=("#32294e" if k else accent),
                width=1,
            )
    elif name == "Future":
        for x in (18, 174):
            for y in (62, 246):
                dx = 18 if x == 18 else -18
                dy = 18 if y == 62 else -18
                d.line([(x + dx, y), (x, y), (x, y + dy)], fill=accent, width=3)
    elif name == "Terminal":
        for y in range(55, 250, 12):
            d.line((20, y, 172, y), fill="#183b28")
        d.text((18, 65), "SYS / TIME", font=load_font(12), fill=accent)
        d.text((91, 125), ":", font=load_font(20), fill=accent, anchor="mm")
    elif name == "Zumrut":
        for k in (0, 8, 16):
            d.polygon(
                [(96, 48 + k), (177 - k, 150), (96, 252 - k), (15 + k, 150)],
                outline=accent,
                width=1,
            )
    elif name == "Chronograph":
        for i in range(60):
            t = math.radians(i * 6 - 90)
            r = 69 if i % 5 == 0 else 76
            d.line(
                (
                    96 + r * math.cos(t),
                    150 + r * math.sin(t),
                    96 + 82 * math.cos(t),
                    150 + 82 * math.sin(t),
                ),
                fill=accent if i % 5 == 0 else "#555555",
                width=2 if i % 5 == 0 else 1,
            )
    elif name == "Editorial":
        d.rectangle((12, 150, 180, 250), fill="#202020")
        d.ellipse((16, 34, 24, 42), fill="#bd302b")
    else:
        d.line((32, 250, 160, 250), fill=accent, width=2)

    for y, label in [(266, "PIL %"), (350, "ADIM")]:
        if name == "Terminal":
            d.rectangle((20, y, 172, y + 76), outline="#315b40", width=1)
        elif name == "Editorial":
            d.rectangle((20, y, 172, y + 76), fill="#202020")
        elif name == "Future":
            d.polygon(
                [(20, y + 12), (32, y), (172, y), (172, y + 64), (160, y + 76), (20, y + 76)],
                fill="#14242c",
                outline=accent,
            )
        else:
            d.rounded_rectangle((24, y, 168, y + 76), radius=18, fill="#202326")
        d.text((96, y + 9), label, font=load_font(17), anchor="mt", fill="#91a9b8")

    d.text((96, 40), name.upper(), font=load_font(17), anchor="mt", fill=accent)

    if face.get("bottomMode") == "heartRate":
        d.text((24, 444), "NABIZ", font=load_font(13), fill=accent)
        d.text((24, 460), "BPM", font=load_font(11), fill=accent)
    else:
        d.text((96, 436), "TARIH", font=load_font(12), anchor="mt", fill=accent)
        d.text((96, 463), "/", font=load_font(18), anchor="mm", fill=accent)

    return bg


def generate_design(
    design_name: str,
    out_dir: Path,
    designs_path: Path = DEFAULT_DESIGNS_PATH,
) -> Path:
    face = get_face_spec(design_name, designs_path)
    name = face["name"]
    accent = face["accent"]
    is_arabic = face.get("style") == "arabic"

    images_dir = out_dir / "images"
    output_dir = out_dir / "output"
    images_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    bg = _draw_background(face)
    bg.convert("RGB").save(images_dir / "bg.png")

    root = ET.Element("FaceProject", DeviceType=DEVICE_TYPE, Id=str(face["projectId"]))
    screen = ET.SubElement(root, "Screen", Title=name, Bitmap="preview.png")
    ET.SubElement(
        screen,
        "Widget",
        Shape="30",
        Name="Background",
        Bitmap="bg.png",
        X="0",
        Y="0",
        Width=str(SCREEN_W),
        Height=str(SCREEN_H),
        Alpha="255",
        Visible_Src="0",
    )

    preview = bg.copy()

    def add_number(
        widget: str,
        source: str,
        x: int,
        y: int,
        w: int,
        h: int,
        count: int,
        size: int,
        color: str,
        sample: str,
    ) -> None:
        files = []
        fnt = load_font(size, bold=True)
        for n in range(10):
            im = Image.new("RGBA", (w, h))
            glyph = chr(0x660 + n) if is_arabic else str(n)
            ImageDraw.Draw(im).text((w / 2, h / 2), glyph, font=fnt, anchor="mm", fill=color)
            fn = f"{widget}_{n}.png"
            im.save(images_dir / fn)
            files.append(fn)
        ET.SubElement(
            screen,
            "Widget",
            Shape="32",
            Name=widget,
            BitmapList="|".join(files),
            X=str(x + count * w // 2),
            Y=str(y),
            Width=str(w),
            Height=str(h),
            Alpha="255",
            Visible_Src="0",
            Digits=str(count),
            Alignment="0",
            Value_Src=source,
            Spacing="0",
            Blanking="0",
        )
        for i, ch in enumerate(sample):
            im = Image.open(images_dir / files[int(ch)])
            preview.alpha_composite(im, (x + i * w, y))

    # Analog or Digital time widgets (eliminates V8 Chronograph wasted Hour/Minute PNG generation)
    if "analog" in face:
        analog = face["analog"]
        canvas_sz = int(analog["canvasSize"])
        px, py = int(analog["pivotX"]), int(analog["pivotY"])
        attrs = dict(
            Shape=str(analog["shape"]),
            Name="Analog",
            X=str(analog["x"]),
            Y=str(analog["y"]),
            Width=str(analog["width"]),
            Height=str(analog["height"]),
            Alpha="255",
            Visible_Src="0",
            HourHandCorrection_En="0",
            MinuteHandCorrection_En="0",
            Background_ImageName="",
            BgImage_rotate_xc="0",
            BgImage_rotate_yc="0",
        )
        for hand_name in ("Hour", "Minute", "Second"):
            hspec = analog["hands"][hand_name]
            im = Image.new("RGBA", (canvas_sz, canvas_sz))
            dr = ImageDraw.Draw(im)
            dr.line(
                (px, py + 6, px, py - int(hspec["length"])),
                fill=hspec["color"],
                width=int(hspec["width"]),
            )
            fn = f"{hand_name}Hand.png"
            im.save(images_dir / fn)
            attrs[hspec["attr"]] = fn
            attrs[f"{hand_name}Image_rotate_xc"] = str(px)
            attrs[f"{hand_name}Image_rotate_yc"] = str(py)
            preview.alpha_composite(
                im.rotate(-int(hspec["previewAngle"]), resample=Image.Resampling.BICUBIC),
                (int(analog["x"]) + (int(analog["width"]) - canvas_sz) // 2,
                 int(analog["y"]) + (int(analog["height"]) - canvas_sz) // 2),
            )
        ET.SubElement(screen, "Widget", attrs)
    else:
        for widget_name, sample in (("Hour", "12"), ("Minute", "34")):
            ly = face["layouts"][widget_name]
            color = ly.get("colorOverride", accent)
            add_number(
                widget_name,
                ly["src"],
                int(ly["x"]),
                int(ly["y"]),
                int(ly["w"]),
                int(ly["h"]),
                int(ly["digits"]),
                int(ly["size"]),
                color,
                sample,
            )

    # Shared V8 metrics
    add_number("Battery", "0841", 54, 300, 28, 36, 3, 32, "#ffffff", "089")
    add_number("Steps", "0821", 26, 384, 28, 40, 5, 30, "#ffffff", "06428")

    if face.get("bottomMode") == "heartRate":
        add_number("HeartRate", "0822", 100, 440, 22, 34, 3, 26, accent, "072")
    else:
        add_number("Day", "1812", 40, 452, 20, 28, 2, 23, accent, "25")
        add_number("Month", "1012", 112, 452, 20, 28, 2, 23, accent, "12")

    preview.save(out_dir / "full-preview.png")
    preview.convert("RGBA").resize((PREVIEW_W, PREVIEW_H), Image.Resampling.LANCZOS).save(
        images_dir / "preview.png"
    )
    fprj_path = out_dir / "studio.fprj"
    ET.ElementTree(root).write(fprj_path, encoding="utf-8", xml_declaration=True)
    return fprj_path


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate Band Studio V8 watchface project (.fprj + PNG assets)")
    ap.add_argument("--design", required=True, help="Design name from collection/designs.json")
    ap.add_argument("--out", type=Path, default=Path("prototype"), help="Output prototype directory")
    ap.add_argument("--designs-json", type=Path, default=DEFAULT_DESIGNS_PATH)
    args = ap.parse_args()
    fprj = generate_design(args.design, args.out, args.designs_json)
    print(f"Generated {args.design} -> {fprj}")


if __name__ == "__main__":
    main()
