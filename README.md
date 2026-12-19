# figlint

Zero-dependency Python (`figlint`) and Node.js (`npx @openscifig/figlint`) CLIs and libraries for checking scientific graphical abstracts and table-of-contents (TOC) graphics against **verified** publisher guidelines before submission.

Maintained by **OpenSciFig** (backed by [SciDraw AI](https://scidrawai.com)).

## Verified Publishers (`SPECS_CHECKED = 2026-12-08`)

Every numeric requirement was verified directly on the publisher's own author guidance page:

- **Elsevier** (`elsevier`) — min `1328 x 531 px`, `2.5 : 1`, `300 dpi`
- **MDPI** (`mdpi`) — min `1100 x 560 px`
- **IEEE** (`ieee`) — exact `660 x 295 px`, `300 dpi`, max `45 KB`
- **ACS** (`acs`) — max `8.25 x 4.45 cm`, `300 dpi`
- **RSC Advances** (`rsc-advances`) — max `8.0 x 4.0 cm`, `600 dpi`, `TIFF`

Five additional publishers (`cell`, `wiley`, `springer-nature`, `taylor-francis`, `frontiers`) include official guide links only (`verified=False`) with no invented numbers.

## Install

### Node.js (`npm/` — zero dependencies)

```bash
# Run without installing
npx @openscifig/figlint specs
npx @openscifig/figlint check figure.png --journal elsevier
npx @openscifig/figlint mcp-config cursor
```

### Python

```bash
pip install figlint
# With optional grayscale colour-clash detection:
pip install "figlint[color]"
```

## CLI Usage

```bash
# List verified publisher rules
figlint specs
figlint specs --json

# Check a figure (exit code 0 = no fails, 1 = one or more fails)
figlint check figure.png --journal elsevier
figlint check gagraphic.jpg --journal ieee --json
```

## Web Tool & MCP Integration

- Browser-based checker (nothing uploaded): https://scidrawai.com/tools/graphical-abstract-maker
- Free MCP server (`lookup_graphical_abstract_spec`, no API key): https://scidrawai.com/mcp
- Hugging Face Space: https://huggingface.co/spaces/openscifig/figlint
- OpenSciFig Benchmark technical report (Preprint DOI): https://doi.org/10.5281/zenodo.25406516
- OpenSciFig Benchmark dataset (DOI): https://doi.org/10.5281/zenodo.25404782

## License

MIT — see [LICENSE](./LICENSE).
