"""Graphical abstract (and table-of-contents graphic) requirements by publisher.

Ported 1:1 from SciDraw AI's verified spec dataset (https://scidrawai.com/tools/graphical-abstract-maker).
Every ``verified=True`` entry was read on the publisher's own author guidance
page on ``SPECS_CHECKED``. Entries whose official page could not be read keep
``verified=False`` and carry only the official link — no numbers are filled in
from secondary sources.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal

SPECS_CHECKED = "2026-12-08"

ACS_URL = (
    "https://pubsapp.acs.org/paragonplus/submission/"
    "toc_abstract_graphics_guidelines.pdf"
)


@dataclass(frozen=True)
class PixelRule:
    w: int
    h: int
    rule: Literal["min", "exact"]


@dataclass(frozen=True)
class BoxCm:
    w: float
    h: float


@dataclass(frozen=True)
class DisplaySize:
    w: int
    h: int


@dataclass(frozen=True)
class MinText:
    px: int | None = None
    pt: float | None = None


@dataclass(frozen=True)
class JournalSpec:
    id: str
    publisher: str
    applies_to: str
    verified: bool
    url: str
    size: str | None = None
    pixels: PixelRule | None = None
    max_cm: BoxCm | None = None
    ratio: float | None = None
    min_dpi: int | None = None
    formats: tuple[str, ...] = ()
    formats_preferred: bool = False
    max_file_kb: int | None = None
    text: str | None = None
    fonts: str | None = None
    min_text: MinText | None = None
    display: DisplaySize | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)
    policy_url: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


JOURNAL_SPECS: list[JournalSpec] = [
    JournalSpec(
        id="elsevier",
        publisher="Elsevier",
        applies_to=(
            "Elsevier journals, unless the journal's own guide for authors differs"
        ),
        verified=True,
        size="At least 1328 x 531 px (w x h), ratio 500 : 200",
        pixels=PixelRule(w=1328, h=531, rule="min"),
        ratio=2.5,
        min_dpi=300,
        formats=("TIFF", "EPS", "PDF", "MS Office"),
        formats_preferred=True,
        text=(
            "No extra text, outline or synopsis. Every label must be inside the image."
        ),
        fonts="Times, Arial, Courier or Symbol",
        display=DisplaySize(w=500, h=200),
        notes=(
            "Shown on ScienceDirect scaled into a 500 x 200 px window.",
            "Read top to bottom or left to right, with a clear start and end.",
            'No "graphical abstract" heading and no unnecessary white space.',
            (
                "Use a dedicated scientific illustration tool, not ChatGPT, DALL-E "
                "or Midjourney, on a plan that licenses publication, and name the "
                "tool in the caption."
            ),
        ),
        url=(
            "https://www.elsevier.com/researcher/author/tools-and-resources/"
            "graphical-abstract"
        ),
        policy_url=(
            "https://www.elsevier.com/about/policies-and-standards/"
            "generative-ai-policies-for-journals"
        ),
    ),
    JournalSpec(
        id="mdpi",
        publisher="MDPI",
        applies_to="All MDPI journals",
        verified=True,
        size="At least 1100 x 560 px (w x h)",
        pixels=PixelRule(w=1100, h=560, rule="min"),
        formats=("PNG", "JPEG", "TIFF"),
        text="Avoid large blocks of text and large blank spaces.",
        fonts="Times, Arial, Courier, Helvetica, Ubuntu or Calibri",
        notes=(
            (
                "Must not be the same as a figure in the paper, a stack of "
                "sub-figures, or the text abstract plus a picture."
            ),
            (
                "Original, unpublished artwork; no copyrighted material, trademarks, "
                "stamps or currency."
            ),
            "Shown online only; usually absent from the PDF.",
        ),
        url="https://www.mdpi.com/authors/layout",
    ),
    JournalSpec(
        id="ieee",
        publisher="IEEE",
        applies_to="IEEE journals that publish graphical abstracts",
        verified=True,
        size="660 x 295 px",
        pixels=PixelRule(w=660, h=295, rule="exact"),
        ratio=660 / 295,
        min_dpi=300,
        formats=(
            "JPG",
            "TIF",
            "PNG",
            "GIF",
            "DOC",
            "DOCX",
            "PDF",
            "PS",
            "EPS",
            "BMP",
        ),
        max_file_kb=45,
        text="Labels only; no sentences or paragraphs. Include a caption.",
        fonts="Sans serif, such as Arial, Helvetica or Verdana, 16 px or larger",
        min_text=MinText(px=16),
        notes=(
            "Peer reviewed with the article; upload it at submission.",
            "Text contrast at least 4.5 : 1 (WCAG).",
            'Converted to JPG for publication; name the file "gagraphic".',
        ),
        url=(
            "https://journals.ieeeauthorcenter.ieee.org/"
            "create-your-ieee-journal-article/prepare-supplementary-materials/"
            "#graphicalabstract"
        ),
    ),
    JournalSpec(
        id="acs",
        publisher="ACS (TOC / abstract graphic)",
        applies_to="ACS journals",
        verified=True,
        size="Fits in 3.25 x 1.75 in (8.25 x 4.45 cm) at actual size",
        max_cm=BoxCm(w=8.25, h=4.45),
        min_dpi=300,
        formats=(
            "TIF (300 dpi colour, 1200 dpi black and white)",
            "EPS (RGB)",
        ),
        text=(
            "Labels for compounds, reaction arrows and diagrams; avoid long phrases."
        ),
        fonts="Sans serif such as Helvetica, 8 pt preferred, never below 6 pt",
        min_text=MinText(pt=6),
        notes=(
            "Entirely original, unpublished artwork created by one of the coauthors.",
            "No photographs or caricatures of people, no logos or trademarked items.",
            "Avoid a graphic that already appears in the manuscript.",
            (
                'Label it "For Table of Contents Only" on the last page of the '
                "manuscript."
            ),
        ),
        url=ACS_URL,
    ),
    JournalSpec(
        id="rsc-advances",
        publisher="RSC Advances (table of contents entry)",
        applies_to="RSC Advances; other RSC journals publish their own guide",
        verified=True,
        size="At most 8 cm wide x 4 cm high; use the full space",
        max_cm=BoxCm(w=8.0, h=4.0),
        min_dpi=600,
        formats=("TIFF",),
        text=(
            "1-2 sentences, at most 250 characters, supplied as editable text. "
            "Not a caption of the image."
        ),
        notes=(
            "Submitted at the revision stage.",
            (
                "Original artwork by one of the co-authors; preferably not reused "
                "in the article."
            ),
            (
                "If AI tools helped, confirm they were trained on fully licensed "
                "data and the licence allows commercial reuse."
            ),
            "Avoid complex schematics, spectra, logos and brand names.",
        ),
        url=(
            "https://www.rsc.org/publishing/publish-with-us/"
            "publish-a-journal-article/rsc-advances"
        ),
    ),
    JournalSpec(
        id="cell",
        publisher="Cell Press",
        applies_to="Cell and Cell Press journals",
        verified=False,
        url="https://www.cell.com/information-for-authors/graphical-abstract",
    ),
    JournalSpec(
        id="wiley",
        publisher="Wiley",
        applies_to="Each Wiley journal sets its own table-of-contents graphic",
        verified=False,
        url="https://authors.wiley.com/",
    ),
    JournalSpec(
        id="springer-nature",
        publisher="Springer Nature",
        applies_to="Journals that ask for a graphical abstract",
        verified=False,
        url="https://www.springernature.com/gp/authors/publish-an-article",
    ),
    JournalSpec(
        id="taylor-francis",
        publisher="Taylor & Francis",
        applies_to="Journals that ask for a graphical abstract",
        verified=False,
        url="https://authorservices.taylorandfrancis.com/",
    ),
    JournalSpec(
        id="frontiers",
        publisher="Frontiers",
        applies_to="Frontiers journals",
        verified=False,
        url="https://www.frontiersin.org/guidelines/author-guidelines",
    ),
]

VERIFIED_SPECS: list[JournalSpec] = [s for s in JOURNAL_SPECS if s.verified]


def get_spec(spec_id: str | None) -> JournalSpec | None:
    if not spec_id:
        return None
    normalized = spec_id.strip().lower()
    for spec in JOURNAL_SPECS:
        if spec.id == normalized:
            return spec
    return None


def spec_ratio(spec: JournalSpec) -> float | None:
    """Width / height of the target canvas, when the guide fixes one."""
    if spec.ratio is not None:
        return spec.ratio
    if spec.max_cm is not None:
        return spec.max_cm.w / spec.max_cm.h
    return None


def target_pixels(spec: JournalSpec) -> dict[str, int] | None:
    """Pixel size and resolution for a file that meets the guide."""
    dpi = max(spec.min_dpi or 300, 300)
    if spec.pixels is not None:
        return {"w": spec.pixels.w, "h": spec.pixels.h, "dpi": dpi}
    if spec.max_cm is not None:
        return {
            "w": int((spec.max_cm.w / 2.54) * dpi),
            "h": int((spec.max_cm.h / 2.54) * dpi),
            "dpi": dpi,
        }
    return None


def spec_brief(spec: JournalSpec) -> str:
    """One-line summary of a publisher requirement."""
    parts = [f"Target: {spec.publisher} graphical abstract"]
    if spec.size:
        parts.append(spec.size)
    ratio = spec_ratio(spec)
    if ratio is not None:
        parts.append(f"landscape, {round(ratio, 2)} : 1")
    if spec.fonts:
        parts.append(f"fonts: {spec.fonts}")
    return f"{'; '.join(parts)}."
