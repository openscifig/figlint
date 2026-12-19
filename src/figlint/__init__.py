"""Pre-submission checker for scientific graphical abstracts and TOC graphics."""

from .checker import (
    CheckResult,
    ColourPair,
    GrayscaleResult,
    ImageMeta,
    Lab,
    check_against_spec,
    check_file,
    effective_dpi,
    grayscale_check,
    grayscale_clashes,
    min_label_px,
    parse_image_header,
    rgb_to_lab,
)
from .specs import (
    JOURNAL_SPECS,
    SPECS_CHECKED,
    VERIFIED_SPECS,
    JournalSpec,
    get_spec,
    spec_brief,
    spec_ratio,
    target_pixels,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "SPECS_CHECKED",
    "JOURNAL_SPECS",
    "VERIFIED_SPECS",
    "JournalSpec",
    "get_spec",
    "spec_ratio",
    "target_pixels",
    "spec_brief",
    "ImageMeta",
    "CheckResult",
    "Lab",
    "ColourPair",
    "GrayscaleResult",
    "parse_image_header",
    "effective_dpi",
    "min_label_px",
    "check_against_spec",
    "rgb_to_lab",
    "grayscale_clashes",
    "grayscale_check",
    "check_file",
]
