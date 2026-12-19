# @openscifig/figlint

Zero-dependency Node.js CLI (`npx @openscifig/figlint`) and ESM library for checking scientific graphical abstracts and table-of-contents (TOC) graphics against **verified** publisher guidelines before submission — plus instant copy-ready MCP config for the free [SciDraw AI MCP server](https://scidrawai.com/mcp).

Maintained by **OpenSciFig** (backed by [SciDraw AI](https://scidrawai.com)).

## Quick Start (`npx`)

```bash
# List verified publisher rules (SPECS_CHECKED = 2026-12-08)
npx @openscifig/figlint specs
npx @openscifig/figlint specs --all --json

# Check an image locally (exit code 0 = no fails, 1 = one or more fails)
npx @openscifig/figlint check figure.png --journal elsevier
npx @openscifig/figlint check gagraphic.jpg --journal ieee --json
npx @openscifig/figlint check toc.tif --journal rsc-advances

# Print copy-ready MCP client config for https://scidrawai.com/api/mcp (no API key)
npx @openscifig/figlint mcp-config cursor
npx @openscifig/figlint mcp-config claude-code
npx @openscifig/figlint mcp-config claude-desktop
npx @openscifig/figlint mcp-config codex
```

Or install globally:

```bash
npm install -g @openscifig/figlint
```

## Verified Publisher Specs (`SPECS_CHECKED = 2026-12-08`)

Every numeric requirement was verified directly on the publisher's own author guidance page:

| ID | Publisher | Size / Box | Min DPI | Preferred / Accepted Formats |
| --- | --- | --- | ---: | --- |
| `elsevier` | Elsevier | Min `1328 × 531 px`, `2.5 : 1` | 300 | TIFF, EPS, PDF, MS Office |
| `mdpi` | MDPI | Min `1100 × 560 px` | — | PNG, JPEG, TIFF |
| `ieee` | IEEE | Exact `660 × 295 px` (max 45 KB) | 300 | JPG, TIF, PNG, GIF, DOC/DOCX, PDF, PS, EPS, BMP |
| `acs` | ACS (TOC graphic) | Max `8.25 × 4.45 cm` | 300 | TIF (300 dpi color / 1200 dpi B&W), EPS (RGB) |
| `rsc-advances` | RSC Advances | Max `8.0 × 4.0 cm` | 600 | TIFF |

Five additional publishers (`cell`, `wiley`, `springer-nature`, `taylor-francis`, `frontiers`) are included with official guide links only (`verified: false`) — no numbers are filled in from secondary sources.

## Programmatic API

```js
import { checkFile, getSpec, parseImageHeader, getMcpClientConfigs } from '@openscifig/figlint';

const spec = getSpec('elsevier');
const { meta, checks } = checkFile('./graphical-abstract.png', spec);
console.log(meta, checks);

console.log(getMcpClientConfigs().cursor.config);
```

## Ecosystem & Links

- Browser checker (zero upload): https://scidrawai.com/tools/graphical-abstract-maker
- Free Streamable HTTP MCP & OpenAPI: https://scidrawai.com/mcp
- Glama connector listing: https://glama.ai/mcp/connectors/com.scidrawai/scientific-figures
- Python CLI (PyPI): https://pypi.org/project/figlint/
- Hugging Face Static Space: https://huggingface.co/spaces/openscifig/figlint
- Source repository: https://github.com/openscifig/figlint
- OpenSciFig Benchmark v1.0: https://scidrawai.com/benchmark
- Technical report (Zenodo Preprint DOI): https://doi.org/10.5281/zenodo.25406516
- Benchmark dataset (Zenodo DOI): https://doi.org/10.5281/zenodo.25404782

Note: SciDraw AI (`scidrawai.com`) is not affiliated with `sci-draw.com`, `scidraw.io`, or `scidraw.org`.

## License

MIT — see [LICENSE](./LICENSE).
