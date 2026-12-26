from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DESIGNS_PATH = REPO_ROOT / "collection" / "designs.json"

DEVICE_TYPE = "9"
SCREEN_W = 192
SCREEN_H = 490
PREVIEW_W = 122
PREVIEW_H = 310
BASE_PROJECT_ID = 1461256429
BASE_EMBEDDED_ID = 167210100

VALUE_SOURCES = {
    "Hour": "0811",
    "Minute": "1011",
    "Battery": "0841",
    "Steps": "0821",
    "HeartRate": "0822",
    "Day": "1812",
    "Month": "1012",
}


def load_collection(path: Path = DEFAULT_DESIGNS_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def get_face_spec(name: str, path: Path = DEFAULT_DESIGNS_PATH) -> dict[str, Any]:
    col = load_collection(path)
    for face in col["faces"]:
        if face["name"].lower() == name.lower():
            return face
    raise KeyError(f"Unknown design name: {name}")


def compute_embedded_id(project_id: int) -> str:
    ident = str(BASE_EMBEDDED_ID + int(project_id) - BASE_PROJECT_ID)
    if len(ident) != 9 or not ident.isdigit():
        raise ValueError(f"Computed embedded ID is not 9 digits: {ident}")
    return ident


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Windows (CI), Linux ve Android/Termux uyumlu font yükleyici."""
    candidates = (
        [
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/system/fonts/Roboto-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/system/fonts/Roboto-Regular.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).is_file():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()
