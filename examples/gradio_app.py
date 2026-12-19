"""Gradio Hugging Face Space for FigLint."""

from __future__ import annotations

import sys
from pathlib import Path

# Support standalone Space deployment (bundled ./figlint) or editable repo checkout.
_HERE = Path(__file__).resolve().parent
for _candidate in (_HERE, _HERE.parent / "src"):
    if (_candidate / "figlint").is_dir() and str(_candidate) not in sys.path:
        sys.path.insert(0, str(_candidate))

import gradio as gr
from PIL import Image

from figlint import SPECS_CHECKED, VERIFIED_SPECS, check_file, get_spec

JOURNAL_CHOICES = [(f"{s.publisher} ({s.id})", s.id) for s in VERIFIED_SPECS]


def inspect_figure(image_path: str | None, journal_id: str):
    if not image_path:
        return "Upload an image file to run checks.", [], None
    spec = get_spec(journal_id)
    if spec is None or not spec.verified:
        return f"Unsupported publisher id: {journal_id}", [], None

    meta, checks = check_file(image_path, spec, check_grayscale=True)
    has_fail = any(c.status == "fail" for c in checks)
    has_warn = any(c.status == "warn" for c in checks)
    badge = "FAIL" if has_fail else ("WARN" if has_warn else "PASS")
    dpi_text = f"{meta.dpi:g} dpi" if meta.dpi is not None else "no dpi tag"
    summary = (
        f"### Result: **{badge}** — {spec.publisher}\n\n"
        f"- **Detected:** `{meta.format.upper()}`, `{meta.width} × {meta.height} px`, `{dpi_text}`\n"
        f"- **Official guide:** [{spec.publisher}]({spec.url}) (checked `{SPECS_CHECKED}`)"
    )
    rows = [[c.status.upper(), c.label, c.detail] for c in checks]
    gray = Image.open(image_path).convert("L")
    return summary, rows, gray


with gr.Blocks(title="FigLint — Scientific Figure Pre-Submission Checker") as demo:
    gr.Markdown(
        "# FigLint — Scientific Figure Pre-Submission Checker\n"
        "Check graphical abstracts and TOC graphics against **verified** publisher rules "
        f"(last checked `{SPECS_CHECKED}`)."
    )
    with gr.Row():
        with gr.Column(scale=1):
            img_input = gr.Image(
                label="Upload Graphical Abstract (PNG, JPG, TIFF, WebP)",
                type="filepath",
            )
            journal_dropdown = gr.Dropdown(
                choices=JOURNAL_CHOICES,
                value="elsevier",
                label="Publisher Specification",
            )
            run_btn = gr.Button("Check Figure", variant="primary")
        with gr.Column(scale=1):
            summary_md = gr.Markdown("Upload an image and click **Check Figure**.")
            results_table = gr.Dataframe(
                headers=["Status", "Check", "Detail"],
                datatype=["str", "str", "str"],
                interactive=False,
                wrap=True,
            )
            gray_preview = gr.Image(label="Grayscale Readability Preview", interactive=False)

    run_btn.click(
        fn=inspect_figure,
        inputs=[img_input, journal_dropdown],
        outputs=[summary_md, results_table, gray_preview],
    )
    img_input.change(
        fn=inspect_figure,
        inputs=[img_input, journal_dropdown],
        outputs=[summary_md, results_table, gray_preview],
    )

    gr.Markdown(
        "---\n"
        "Open-source checker by **OpenSciFig**: "
        "[GitHub (`openscifig/figlint`)](https://github.com/openscifig/figlint) · "
        "[Browser Checker](https://scidrawai.com/tools/graphical-abstract-maker) · "
        "[Free MCP Server](https://scidrawai.com/mcp)"
    )

if __name__ == "__main__":
    demo.launch()
