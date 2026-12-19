---
title: FigLint — Scientific Figure Pre-Submission Checker
emoji: 🔬
colorFrom: blue
colorTo: green
sdk: static
app_file: index.html
pinned: false
license: mit
short_description: Check graphical abstracts against verified publisher rules
---

# FigLint — Scientific Figure Pre-Submission Checker

Runs **100% locally in your browser** — uploaded images never leave your device.

Check format, pixel dimensions, aspect ratio, effective print DPI, file size, minimum readable label height, and CIE Lab grayscale colour clashes against verified publisher guidelines (`elsevier`, `mdpi`, `ieee`, `acs`, `rsc-advances`; checked `2026-12-08`).

Powered by [openscifig/figlint](https://github.com/openscifig/figlint) and backed by [SciDraw AI](https://scidrawai.com/tools/graphical-abstract-maker).

- Free MCP endpoint (no API key): https://scidrawai.com/mcp
- Benchmark dataset: https://huggingface.co/datasets/openscifig/scifig-benchmark
