from __future__ import annotations

import argparse
import re
from pathlib import Path

RLE3_PATCH = (
    'if (watchType == WatchType.MiBand8 && (type == 1 || type == 2 || type == 4) '
    '&& decData.Length == (long)width * height * type && rle != 0x10 && rle != 0x06) '
    'pxls = decData;'
)
PREVIEW_LOG = (
    'Console.WriteLine($"PREVIEW_DECODE width={width} height={height} '
    'type={type} rle={rle} decoded={pxls.Length} expected={width*height*type}");'
)


def patch_unpack_mi_color_face(decoder_dir: Path) -> None:
    """Applies the verified V8 RLE3 fix and non-interactive ReadKey patch to UnpackMiColorFace."""
    decompiler_cs = decoder_dir / "Decompiler" / "FaceV2Decompiler.cs"
    src = decompiler_cs.read_text(encoding="utf-8")

    proc_idx = src.find("private void ProcessPreview(")
    if proc_idx < 0:
        raise RuntimeError("ProcessPreview method not found in FaceV2Decompiler.cs")

    needle = "byte[] bmp = null;"
    pos = src.find(needle, proc_idx)
    if pos < 0:
        raise RuntimeError("Preview instrumentation location missing in FaceV2Decompiler.cs")

    if "PREVIEW_DECODE" not in src:
        src = src[:pos] + PREVIEW_LOG + "\n" + src[pos:]

    if RLE3_PATCH not in src:
        src, count = re.subn(
            r"(?m)^(\s*)switch \(rle\)",
            lambda m: f"{m.group(1)}{RLE3_PATCH}\n{m.group(1)}switch (rle)",
            src,
        )
        if count == 0:
            raise RuntimeError("switch (rle) location missing in FaceV2Decompiler.cs")

    decompiler_cs.write_text(src, encoding="utf-8")

    program_cs = decoder_dir / "Program.cs"
    prog = program_cs.read_text(encoding="utf-8")
    if "Console.IsInputRedirected" not in prog:
        prog = re.sub(
            r"Console\.ReadKey\([^;]*\);",
            "if (!Console.IsInputRedirected) Console.ReadKey();",
            prog,
        )
        program_cs.write_text(prog, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Patch UnpackMiColorFace with V8 RLE3 fix")
    ap.add_argument("decoder_dir", type=Path)
    args = ap.parse_args()
    patch_unpack_mi_color_face(args.decoder_dir)
    print(f"Patched UnpackMiColorFace in {args.decoder_dir}")


if __name__ == "__main__":
    main()
