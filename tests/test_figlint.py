"""Unit tests for figlint (pure standard library, zero external deps)."""

from __future__ import annotations

import io
import json
import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from figlint.checker import (
    check_against_spec,
    effective_dpi,
    grayscale_check,
    grayscale_clashes,
    parse_image_header,
    rgb_to_lab,
)
from figlint.cli import main as cli_main
from figlint.specs import JOURNAL_SPECS, SPECS_CHECKED, VERIFIED_SPECS, get_spec


def _make_png(width: int, height: int, dpi: float | None = None) -> bytes:
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    chunks = [b"\x89PNG\r\n\x1a\n"]
    chunks.append(struct.pack(">I", len(ihdr_data)) + b"IHDR" + ihdr_data + b"\x00\x00\x00\x00")
    if dpi is not None:
        ppm = round(dpi / 0.0254)
        phys_data = struct.pack(">IIB", ppm, ppm, 1)
        chunks.append(struct.pack(">I", len(phys_data)) + b"pHYs" + phys_data + b"\x00\x00\x00\x00")
    chunks.append(struct.pack(">I", 0) + b"IEND" + b"\x00\x00\x00\x00")
    return b"".join(chunks)


def _make_jpeg(width: int, height: int, dpi: int = 300) -> bytes:
    app0 = b"JFIF\x00\x01\x02\x01" + struct.pack(">HH", dpi, dpi) + b"\x00\x00"
    app0_seg = b"\xff\xe0" + struct.pack(">H", len(app0) + 2) + app0
    sof_body = b"\x08" + struct.pack(">HH", height, width) + b"\x03\x01\x11\x00\x02\x11\x00\x03\x11\x00"
    sof_seg = b"\xff\xc0" + struct.pack(">H", len(sof_body) + 2) + sof_body
    return b"\xff\xd8" + app0_seg + sof_seg + b"\xff\xd9"


def _make_tiff(width: int, height: int, dpi: int = 600, le: bool = True) -> bytes:
    endian = "<" if le else ">"
    header = (b"II" if le else b"MM") + struct.pack(endian + "HI", 42, 8)
    num_tags = 4
    ifd_offset = 8
    entries_size = 2 + num_tags * 12 + 4
    rat_offset = ifd_offset + entries_size

    def entry(tag: int, typ: int, count: int, val: int) -> bytes:
        if typ == 3:
            val_bytes = struct.pack(endian + "H", val) + b"\x00\x00"
        else:
            val_bytes = struct.pack(endian + "I", val)
        return struct.pack(endian + "HHI", tag, typ, count) + val_bytes

    entries = [
        entry(256, 4, 1, width),
        entry(257, 4, 1, height),
        entry(282, 5, 1, rat_offset),
        entry(296, 3, 1, 2),  # inches
    ]
    ifd = struct.pack(endian + "H", num_tags) + b"".join(entries) + b"\x00\x00\x00\x00"
    rational = struct.pack(endian + "II", dpi, 1)
    return header + ifd + rational


class TestSpecsAndHeaders(unittest.TestCase):
    def test_verified_specs_exact_set(self) -> None:
        self.assertEqual(SPECS_CHECKED, "2026-12-08")
        self.assertEqual(
            [s.id for s in VERIFIED_SPECS],
            ["elsevier", "mdpi", "ieee", "acs", "rsc-advances"],
        )
        self.assertEqual(len(JOURNAL_SPECS), 10)
        self.assertIsNone(get_spec("nonexistent"))

    def test_parse_png_dpi(self) -> None:
        m300 = parse_image_header(_make_png(1500, 600, dpi=300))
        self.assertEqual(m300.format, "png")
        self.assertEqual((m300.width, m300.height), (1500, 600))
        self.assertAlmostEqual(m300.dpi or 0, 300.0, delta=0.5)

        m72 = parse_image_header(_make_png(1000, 400, dpi=72))
        self.assertAlmostEqual(m72.dpi or 0, 72.0, delta=0.5)

    def test_parse_jpeg_and_tiff(self) -> None:
        jm = parse_image_header(_make_jpeg(660, 295, dpi=300))
        self.assertEqual(jm.format, "jpeg")
        self.assertEqual((jm.width, jm.height), (660, 295))
        self.assertEqual(jm.dpi, 300.0)

        tm = parse_image_header(_make_tiff(1890, 945, dpi=600, le=True))
        self.assertEqual(tm.format, "tiff")
        self.assertEqual((tm.width, tm.height), (1890, 945))
        self.assertEqual(tm.dpi, 600.0)

        tmb = parse_image_header(_make_tiff(1200, 600, dpi=300, le=False))
        self.assertEqual(tmb.format, "tiff")
        self.assertEqual((tmb.width, tmb.height), (1200, 600))
        self.assertEqual(tmb.dpi, 300.0)


class TestPublisherChecks(unittest.TestCase):
    def test_elsevier_pass_and_fail(self) -> None:
        spec = get_spec("elsevier")
        assert spec is not None

        ok_meta = parse_image_header(_make_tiff(1500, 600, dpi=300))
        ok_res = {r.id: r.status for r in check_against_spec(ok_meta, spec)}
        self.assertEqual(ok_res["format"], "pass")
        self.assertEqual(ok_res["pixels"], "pass")
        self.assertEqual(ok_res["ratio"], "pass")
        self.assertEqual(ok_res["dpi"], "pass")

        bad_meta = parse_image_header(_make_png(1000, 400, dpi=72))
        bad_res = {r.id: r.status for r in check_against_spec(bad_meta, spec)}
        self.assertEqual(bad_res["format"], "warn")  # preferred formats
        self.assertEqual(bad_res["pixels"], "fail")
        self.assertEqual(bad_res["ratio"], "pass")
        self.assertEqual(bad_res["dpi"], "warn")

    def test_ieee_exact_and_filesize(self) -> None:
        spec = get_spec("ieee")
        assert spec is not None
        meta = parse_image_header(_make_jpeg(660, 295, dpi=300))
        res = {r.id: r.status for r in check_against_spec(meta, spec, file_bytes=20_000)}
        self.assertEqual(res["pixels"], "pass")
        self.assertEqual(res["filesize"], "pass")

        big_res = {r.id: r.status for r in check_against_spec(meta, spec, file_bytes=80_000)}
        self.assertEqual(big_res["filesize"], "warn")

    def test_mdpi_acs_rsc_effective_dpi(self) -> None:
        mdpi = get_spec("mdpi")
        acs = get_spec("acs")
        rsc = get_spec("rsc-advances")
        assert mdpi and acs and rsc

        self.assertEqual(
            {r.id: r.status for r in check_against_spec(parse_image_header(_make_png(1100, 560)), mdpi)}["pixels"],
            "pass",
        )
        self.assertGreaterEqual(effective_dpi(975, 526, acs.max_cm.w, acs.max_cm.h), 300)  # type: ignore[union-attr]
        rsc_fail = {
            r.id: r.status
            for r in check_against_spec(parse_image_header(_make_png(900, 450)), rsc)
        }
        self.assertEqual(rsc_fail["format"], "fail")
        self.assertEqual(rsc_fail["dpi"], "fail")


class TestGrayscaleAndCli(unittest.TestCase):
    def test_rgb_to_lab_and_grayscale_clash(self) -> None:
        white = rgb_to_lab(255, 255, 255)
        self.assertAlmostEqual(white.l, 100.0, delta=0.5)

        # Two saturated colours engineered to share nearly identical lightness.
        buf = bytearray()
        for _ in range(50):
            buf.extend([220, 60, 60, 255])
        for _ in range(50):
            buf.extend([50, 145, 70, 255])
        gs = grayscale_clashes(buf)
        self.assertEqual(len(gs.colours), 2)
        self.assertTrue(len(gs.clashes) >= 1)
        chk = grayscale_check(gs)
        self.assertEqual(chk.status, "warn")

    def test_cli_specs_and_check_exit_codes(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["specs", "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(out.getvalue())
        self.assertEqual(len(parsed["specs"]), 5)

        with tempfile.TemporaryDirectory() as td:
            good_path = Path(td) / "ok.png"
            good_path.write_bytes(_make_png(1200, 600, dpi=300))
            out_ok = io.StringIO()
            with redirect_stdout(out_ok):
                code_ok = cli_main(["check", str(good_path), "--journal", "mdpi", "--no-grayscale", "--json"])
            self.assertEqual(code_ok, 0)
            self.assertTrue(json.loads(out_ok.getvalue())["passed"])

            bad_path = Path(td) / "small.png"
            bad_path.write_bytes(_make_png(800, 400, dpi=72))
            out_bad = io.StringIO()
            with redirect_stdout(out_bad):
                code_bad = cli_main(["check", str(bad_path), "--journal", "elsevier", "--no-grayscale", "--json"])
            self.assertEqual(code_bad, 1)
            self.assertFalse(json.loads(out_bad.getvalue())["passed"])


if __name__ == "__main__":
    unittest.main()
