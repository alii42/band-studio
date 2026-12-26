from __future__ import annotations

import struct
from pathlib import Path

from band_studio.config import DEFAULT_DESIGNS_PATH, load_collection
from band_studio.generator import generate_design
from band_studio.patch_decoder import RLE3_PATCH, patch_unpack_mi_color_face
from band_studio.verifier import verify_source_project
from scripts.audit_binary import audit


def test_all_seven_designs_generate_and_pass_v8_source_checks(tmp_path: Path) -> None:
    col = load_collection(DEFAULT_DESIGNS_PATH)
    assert col["deviceType"] == 9
    assert (col["width"], col["height"]) == (192, 490)
    assert len(col["faces"]) == 7

    seen_project_ids = set()
    seen_embedded_ids = set()

    for face in col["faces"]:
        name = face["name"]
        proto = tmp_path / name
        fprj = generate_design(name, proto, DEFAULT_DESIGNS_PATH)
        assert fprj.is_file()

        info = verify_source_project(proto)
        assert info["project_id"] == face["projectId"]
        assert info["embedded_id"] == face["embeddedId"]
        assert info["project_id"] not in seen_project_ids
        assert info["embedded_id"] not in seen_embedded_ids
        seen_project_ids.add(info["project_id"])
        seen_embedded_ids.add(info["embedded_id"])

        if name == "Chronograph":
            assert info["analog_hand_count"] == 3
            assert not list((proto / "images").glob("Hour_*.png"))
            assert not list((proto / "images").glob("Minute_*.png"))
        else:
            assert info["analog_hand_count"] == 0


def test_audit_binary_accepts_valid_and_rejects_corrupt(tmp_path: Path) -> None:
    header = bytearray(128)
    header[0:4] = bytes.fromhex("5aa53412")
    struct.pack_into("<I", header, 32, 128)
    header[40:49] = b"167210100"
    preview_hdr = struct.pack("<IHHI", 0, 122, 310, 16)
    payload = b"\xaa" * 16
    good = tmp_path / "good.face"
    good.write_bytes(bytes(header) + preview_hdr + payload)

    rep = audit(good)
    assert rep["issues"] == []
    assert rep["id"] == "167210100"
    assert rep["installation_approved"] is False

    bad = tmp_path / "bad.face"
    bad.write_bytes(b"\x00" * 64)
    bad_rep = audit(bad)
    assert "truncated header" in bad_rep["issues"]
    assert "unexpected magic" in bad_rep["issues"]


def test_patch_decoder_injects_rle3_fix_idempotently(tmp_path: Path) -> None:
    dec = tmp_path / "decoder"
    (dec / "Decompiler").mkdir(parents=True)
    decompiler_cs = dec / "Decompiler" / "FaceV2Decompiler.cs"
    decompiler_cs.write_text(
        "class X {\n"
        "  private void ProcessPreview() {\n"
        "    byte[] bmp = null;\n"
        "    switch (rle) { default: break; }\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    program_cs = dec / "Program.cs"
    program_cs.write_text("class P { static void Main() { Console.ReadKey(); } }\n", encoding="utf-8")

    patch_unpack_mi_color_face(dec)
    patch_unpack_mi_color_face(dec)

    patched = decompiler_cs.read_text(encoding="utf-8")
    assert patched.count("PREVIEW_DECODE") == 1
    assert patched.count(RLE3_PATCH) == 1
    assert "Console.IsInputRedirected" in program_cs.read_text(encoding="utf-8")
