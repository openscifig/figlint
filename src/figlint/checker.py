"""Pre-submission checks for finished graphical abstracts and TOC graphics.

Pure-Python binary header parsing (PNG, JPEG, TIFF, GIF, BMP, WebP) with zero
required runtime dependencies. Optional Pillow support enables automatic
grayscale colour-clash checks in ``check_file``.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, Sequence

from .specs import JournalSpec, spec_ratio

ImageFormat = Literal["png", "jpeg", "tiff", "gif", "webp", "bmp", "unknown"]
CheckStatus = Literal["pass", "warn", "fail", "info"]
CheckId = Literal[
    "format", "pixels", "ratio", "dpi", "filesize", "text", "grayscale"
]


@dataclass(frozen=True)
class ImageMeta:
    format: ImageFormat
    width: int | None = None
    height: int | None = None
    dpi: float | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class CheckResult:
    id: CheckId
    status: CheckStatus
    label: str
    detail: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class Lab:
    l: float
    a: float
    b: float


@dataclass(frozen=True)
class ColourPair:
    a: str
    b: str
    lightness_gap: int


@dataclass(frozen=True)
class GrayscaleResult:
    colours: tuple[str, ...]
    clashes: tuple[ColourPair, ...]


def _u16(b: bytes | bytearray, o: int, le: bool) -> int:
    return (b[o] | (b[o + 1] << 8)) if le else ((b[o] << 8) | b[o + 1])


def _u32(b: bytes | bytearray, o: int, le: bool) -> int:
    if le:
        return b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)
    return (b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]


def _round_dpi(value: float) -> float:
    return round(value * 10) / 10


def _parse_tiff(b: bytes | bytearray, start: int) -> dict[str, int | float | None]:
    if start + 8 > len(b):
        return {}
    le = b[start] == 0x49
    ifd = start + _u32(b, start + 4, le)
    if ifd + 2 > len(b):
        return {}
    count = _u16(b, ifd, le)
    width: int | None = None
    height: int | None = None
    xres: float | None = None
    unit = 2
    for i in range(count):
        e = ifd + 2 + i * 12
        if e + 12 > len(b):
            break
        tag = _u16(b, e, le)
        typ = _u16(b, e + 2, le)
        value = _u16(b, e + 8, le) if typ == 3 else _u32(b, e + 8, le)
        if tag == 256:
            width = value
        elif tag == 257:
            height = value
        elif tag == 296:
            unit = value
        elif tag == 282 and typ == 5:
            at = start + _u32(b, e + 8, le)
            if at + 8 <= len(b):
                den = _u32(b, at + 4, le)
                if den:
                    xres = _u32(b, at, le) / den
    dpi: float | None = None
    if xres and unit == 2:
        dpi = _round_dpi(xres)
    elif xres and unit == 3:
        dpi = _round_dpi(xres * 2.54)
    return {"width": width, "height": height, "dpi": dpi}


def _parse_png(b: bytes | bytearray) -> ImageMeta:
    width = _u32(b, 16, False)
    height = _u32(b, 20, False)
    dpi: float | None = None
    o = 8
    while o + 8 <= len(b):
        length = _u32(b, o, False)
        chunk_type = b[o + 4 : o + 8].decode("ascii", errors="ignore")
        if chunk_type == "pHYs" and o + 17 <= len(b):
            ppu = _u32(b, o + 8, False)
            if b[o + 16] == 1:
                dpi = _round_dpi(ppu * 0.0254)
        if chunk_type in ("IDAT", "IEND"):
            break
        o += 12 + length
    return ImageMeta(format="png", width=width, height=height, dpi=dpi)


def _parse_jpeg(b: bytes | bytearray) -> ImageMeta:
    width: int | None = None
    height: int | None = None
    dpi: float | None = None
    o = 2
    while o + 4 <= len(b):
        if b[o] != 0xFF:
            o += 1
            continue
        marker = b[o + 1]
        if marker in (0xD8, 0x01) or (0xD0 <= marker <= 0xD7):
            o += 2
            continue
        length = _u16(b, o + 2, False)
        seg = o + 4
        if (
            marker == 0xE0
            and seg + 10 <= len(b)
            and b[seg] == 0x4A
            and b[seg + 1] == 0x46
        ):
            units = b[seg + 7]
            x = _u16(b, seg + 8, False)
            if units == 1 and x > 1:
                dpi = float(x)
            elif units == 2 and x > 1:
                dpi = _round_dpi(x * 2.54)
        elif (
            marker == 0xE1
            and seg + 14 <= len(b)
            and b[seg : seg + 4] == b"Exif"
        ):
            exif = _parse_tiff(b, seg + 6)
            if exif.get("dpi") and dpi is None:
                dpi = float(exif["dpi"])  # type: ignore[arg-type]
        elif (
            0xC0 <= marker <= 0xCF
            and marker not in (0xC4, 0xC8, 0xCC)
            and seg + 5 <= len(b)
        ):
            height = _u16(b, seg + 1, False)
            width = _u16(b, seg + 3, False)
            break
        o += 2 + length
    return ImageMeta(format="jpeg", width=width, height=height, dpi=dpi)


def parse_image_header(b: bytes | bytearray) -> ImageMeta:
    """Read format, pixel size, and stored DPI tag from raw image bytes."""
    if len(b) >= 24 and b[0] == 0x89 and b[1] == 0x50 and b[2] == 0x4E:
        return _parse_png(b)
    if len(b) >= 4 and b[0] == 0xFF and b[1] == 0xD8:
        return _parse_jpeg(b)
    if len(b) >= 8 and (
        (b[0] == 0x49 and b[1] == 0x49 and b[2] == 0x2A)
        or (b[0] == 0x4D and b[1] == 0x4D and b[3] == 0x2A)
    ):
        info = _parse_tiff(b, 0)
        return ImageMeta(
            format="tiff",
            width=info.get("width"),  # type: ignore[arg-type]
            height=info.get("height"),  # type: ignore[arg-type]
            dpi=info.get("dpi"),  # type: ignore[arg-type]
        )
    if len(b) >= 10 and b[0] == 0x47 and b[1] == 0x49 and b[2] == 0x46:
        return ImageMeta(
            format="gif", width=_u16(b, 6, True), height=_u16(b, 8, True)
        )
    if len(b) >= 26 and b[0] == 0x42 and b[1] == 0x4D:
        raw_h = _u32(b, 22, True)
        if raw_h & 0x80000000:
            raw_h -= 0x100000000
        return ImageMeta(
            format="bmp", width=_u32(b, 18, True), height=abs(raw_h)
        )
    if len(b) >= 12 and b[8:12] == b"WEBP":
        return ImageMeta(format="webp")
    return ImageMeta(format="unknown")


FORMAT_NAMES: dict[ImageFormat, tuple[str, ...]] = {
    "png": ("PNG",),
    "jpeg": ("JPG", "JPEG"),
    "tiff": ("TIF", "TIFF"),
    "gif": ("GIF",),
    "webp": ("WEBP",),
    "bmp": ("BMP",),
    "unknown": (),
}


def _format_accepted(fmt: ImageFormat, accepted: Sequence[str]) -> bool:
    names = FORMAT_NAMES[fmt]
    return any(
        item.upper().startswith(name) for item in accepted for name in names
    )


def effective_dpi(width: int, height: int, box_w_cm: float, box_h_cm: float) -> int:
    """Effective DPI when the image fills the largest printed box."""
    ratio = width / height
    printed_cm = min(box_w_cm, box_h_cm * ratio)
    return round(width / (printed_cm / 2.54))


def min_label_px(spec: JournalSpec, width: int, height: int) -> int | None:
    """Smallest label height (in file pixels) that remains readable."""
    if spec.min_text and spec.min_text.px is not None and spec.pixels is not None:
        return math.ceil(spec.min_text.px * (width / spec.pixels.w))
    if spec.min_text and spec.min_text.pt is not None and spec.max_cm is not None:
        dpi = effective_dpi(width, height, spec.max_cm.w, spec.max_cm.h)
        return math.ceil((spec.min_text.pt / 72) * dpi)
    if spec.display is not None:
        scale = min(spec.display.w / width, spec.display.h / height)
        return math.ceil(8 / scale)
    return None


def check_against_spec(
    meta: ImageMeta,
    spec: JournalSpec,
    file_bytes: int | None = None,
) -> list[CheckResult]:
    """Check parsed image metadata against a publisher specification."""
    out: list[CheckResult] = []
    w, h = meta.width, meta.height

    if spec.formats:
        ok = _format_accepted(meta.format, spec.formats)
        name = "This format" if meta.format == "unknown" else meta.format.upper()
        if ok:
            detail = f"{meta.format.upper()} is accepted."
            status: CheckStatus = "pass"
        elif spec.formats_preferred:
            detail = (
                f"{name} is not one of the preferred formats "
                f"({', '.join(spec.formats)}). Export one of those unless "
                "your journal says otherwise."
            )
            status = "warn"
        else:
            detail = (
                f"{name} is not on the list. Accepted: {', '.join(spec.formats)}."
            )
            status = "fail"
        out.append(
            CheckResult(id="format", status=status, label="File format", detail=detail)
        )

    if not w or not h:
        out.append(
            CheckResult(
                id="pixels",
                status="info",
                label="Pixel size",
                detail="Could not read the pixel size from this file.",
            )
        )
        return out

    if spec.pixels is not None:
        sw, sh, rule = spec.pixels.w, spec.pixels.h, spec.pixels.rule
        if rule == "min":
            status = "pass" if (w >= sw and h >= sh) else "fail"
            detail = (
                f"{w} x {h} px meets the minimum of {sw} x {sh} px."
                if status == "pass"
                else (
                    f"{w} x {h} px is below the minimum of {sw} x {sh} px. "
                    "Export it larger; do not upscale a small raster."
                )
            )
        elif w == sw and h == sh:
            status = "pass"
            detail = f"{w} x {h} px is exactly the required size."
        else:
            status = "warn"
            detail = (
                f"{w} x {h} px; the guide asks for {sw} x {sh} px. "
                "Resize to exactly that before you upload."
            )
        out.append(
            CheckResult(id="pixels", status=status, label="Pixel size", detail=detail)
        )
    else:
        out.append(
            CheckResult(
                id="pixels", status="info", label="Pixel size", detail=f"{w} x {h} px."
            )
        )

    ratio = spec_ratio(spec)
    if ratio is not None:
        actual = w / h
        off = abs(actual - ratio) / ratio
        status = "pass" if off <= 0.03 else ("warn" if off <= 0.1 else "fail")
        box = "printed box" if spec.max_cm is not None else "required shape"
        if status == "pass":
            detail = (
                f"Width / height is {actual:.2f}, matching the {box} ({ratio:.2f})."
            )
        else:
            tail = (
                "The image will not fill the space."
                if spec.max_cm is not None
                else "It will be scaled with empty bands or cropped."
            )
            detail = (
                f"Width / height is {actual:.2f}; the {box} is {ratio:.2f}. {tail}"
            )
        out.append(CheckResult(id="ratio", status=status, label="Shape", detail=detail))

    if spec.max_cm is not None and spec.min_dpi is not None:
        dpi = effective_dpi(w, h, spec.max_cm.w, spec.max_cm.h)
        status = "pass" if dpi >= spec.min_dpi else "fail"
        suffix = "." if dpi >= spec.min_dpi else ". Export more pixels."
        out.append(
            CheckResult(
                id="dpi",
                status=status,
                label="Resolution at print size",
                detail=(
                    f"Filling {spec.max_cm.w} x {spec.max_cm.h} cm gives about "
                    f"{dpi} dpi; the guide asks for {spec.min_dpi} dpi{suffix}"
                ),
            )
        )
    elif spec.min_dpi is not None:
        if meta.dpi is None:
            out.append(
                CheckResult(
                    id="dpi",
                    status="info",
                    label="Resolution tag",
                    detail=(
                        f"The file stores no dpi value. The guide asks for "
                        f"{spec.min_dpi} dpi; save it with a {spec.min_dpi} dpi "
                        "tag if the system checks it."
                    ),
                )
            )
        else:
            ok = meta.dpi >= spec.min_dpi
            out.append(
                CheckResult(
                    id="dpi",
                    status="pass" if ok else "warn",
                    label="Resolution tag",
                    detail=(
                        f"Tagged {meta.dpi:g} dpi; the guide asks for "
                        f"{spec.min_dpi} dpi."
                        if ok
                        else (
                            f"Tagged {meta.dpi:g} dpi; the guide asks for "
                            f"{spec.min_dpi} dpi. The pixel size is what counts "
                            "on screen, but change the tag so a submission check "
                            "does not reject it."
                        )
                    ),
                )
            )

    if spec.max_file_kb is not None and file_bytes is not None:
        kb = round(file_bytes / 1024)
        out.append(
            CheckResult(
                id="filesize",
                status="pass" if kb <= spec.max_file_kb else "warn",
                label="File size",
                detail=f"{kb} KB; recommended under {spec.max_file_kb} KB.",
            )
        )

    label_px = min_label_px(spec, w, h)
    if label_px is not None:
        basis = (
            " (our rule of thumb: about 8 px once the journal shrinks it to its "
            "online window)"
            if (spec.display is not None and spec.min_text is None)
            else ""
        )
        out.append(
            CheckResult(
                id="text",
                status="info",
                label="Smallest label",
                detail=(
                    f"Keep every letter at least {label_px} px tall in this "
                    f"file{basis}."
                ),
            )
        )

    return out


def _to_linear(c: int) -> float:
    v = c / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def rgb_to_lab(r: int, g: int, b: int) -> Lab:
    """Convert 8-bit sRGB colour to CIE Lab."""
    rl, gl, bl = _to_linear(r), _to_linear(g), _to_linear(b)
    x = (0.4124 * rl + 0.3576 * gl + 0.1805 * bl) / 0.95047
    y = 0.2126 * rl + 0.7152 * gl + 0.0722 * bl
    z = (0.0193 * rl + 0.1192 * gl + 0.9505 * bl) / 1.08883

    def _f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else 7.787 * t + 16.0 / 116.0

    return Lab(
        l=116.0 * _f(y) - 16.0,
        a=500.0 * (_f(x) - _f(y)),
        b=200.0 * (_f(y) - _f(z)),
    )


def _hex(r: int, g: int, b: int) -> str:
    return f"#{r:02x}{g:02x}{b:02x}"


def grayscale_clashes(
    rgba: bytes | bytearray | memoryview,
    min_share: float = 0.01,
    max_colours: int = 8,
) -> GrayscaleResult:
    """Find dominant colours that look distinct in RGB but merge in grayscale."""
    buckets: dict[int, list[int]] = {}
    total = 0
    for i in range(0, len(rgba) - 3, 4):
        if rgba[i + 3] < 128:
            continue
        r, g, b = rgba[i], rgba[i + 1], rgba[i + 2]
        if min(r, g, b) > 235 or max(r, g, b) < 30:
            continue
        total += 1
        key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4)
        bk = buckets.get(key)
        if bk is None:
            buckets[key] = [1, r, g, b]
        else:
            bk[0] += 1
            bk[1] += r
            bk[2] += g
            bk[3] += b

    if total == 0:
        return GrayscaleResult(colours=(), clashes=())

    main: list[tuple[str, Lab]] = []
    for bk in sorted(buckets.values(), key=lambda x: x[0], reverse=True):
        if bk[0] / total < min_share:
            continue
        r = round(bk[1] / bk[0])
        g = round(bk[2] / bk[0])
        b = round(bk[3] / bk[0])
        main.append((_hex(r, g, b), rgb_to_lab(r, g, b)))

    distinct: list[tuple[str, Lab]] = []
    for colour, lab in main:
        same = any(
            math.sqrt(
                (d_lab.l - lab.l) ** 2
                + (d_lab.a - lab.a) ** 2
                + (d_lab.b - lab.b) ** 2
            )
            < 12
            for _, d_lab in distinct
        )
        if not same:
            distinct.append((colour, lab))
        if len(distinct) >= max_colours:
            break

    clashes: list[ColourPair] = []
    for i in range(len(distinct)):
        for j in range(i + 1, len(distinct)):
            x = distinct[i][1]
            y = distinct[j][1]
            chroma = math.hypot(x.a - y.a, x.b - y.b)
            gap = abs(x.l - y.l)
            if chroma > 25 and gap < 10:
                clashes.append(
                    ColourPair(
                        a=distinct[i][0],
                        b=distinct[j][0],
                        lightness_gap=round(gap),
                    )
                )

    return GrayscaleResult(
        colours=tuple(c for c, _ in distinct),
        clashes=tuple(clashes),
    )


def grayscale_check(result: GrayscaleResult) -> CheckResult:
    """Turn grayscale colour-clash analysis into a check result."""
    if len(result.colours) < 2:
        return CheckResult(
            id="grayscale",
            status="pass",
            label="Grayscale",
            detail=(
                "One main colour besides black and white, so nothing merges in grey."
            ),
        )
    if not result.clashes:
        return CheckResult(
            id="grayscale",
            status="pass",
            label="Grayscale",
            detail=(
                f"Your {len(result.colours)} main colours stay apart in grey."
            ),
        )
    pairs = "; ".join(f"{p.a} and {p.b}" for p in result.clashes[:3])
    plural = "s turn" if len(result.clashes) > 1 else " turns"
    return CheckResult(
        id="grayscale",
        status="warn",
        label="Grayscale",
        detail=(
            f"{len(result.clashes)} colour pair{plural} into nearly the same grey "
            f"({pairs}). Make one lighter or darker, or add a label or pattern."
        ),
    )


def check_file(
    path: str | Path,
    spec: JournalSpec,
    check_grayscale: bool = True,
) -> tuple[ImageMeta, list[CheckResult]]:
    """Read an image file and run publisher and optional grayscale checks."""
    file_path = Path(path)
    raw = file_path.read_bytes()
    meta = parse_image_header(raw)
    checks = check_against_spec(meta, spec, file_bytes=len(raw))

    if check_grayscale:
        try:
            from PIL import Image  # type: ignore[import-not-found]
        except ImportError:
            checks.append(
                CheckResult(
                    id="grayscale",
                    status="info",
                    label="Grayscale",
                    detail=(
                        "Install optional extra `pip install 'figlint[color]'` "
                        "to enable grayscale colour-clash checks."
                    ),
                )
            )
        else:
            with Image.open(file_path) as img:
                meta_w = meta.width or img.width
                meta_h = meta.height or img.height
                if meta.width is None or meta.height is None:
                    meta = ImageMeta(
                        format=meta.format,
                        width=meta_w,
                        height=meta_h,
                        dpi=meta.dpi,
                    )
                    checks = check_against_spec(meta, spec, file_bytes=len(raw))
                sample = img.convert("RGBA")
                sample.thumbnail((200, 200))
                gs = grayscale_clashes(sample.tobytes())
                checks.append(grayscale_check(gs))

    return meta, checks
