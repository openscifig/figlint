/**
 * Zero-dependency graphical abstract and TOC graphic specification checker.
 * Faithful 1:1 ESM port of OpenSciFig / SciDraw AI rules
 * (https://scidrawai.com/tools/graphical-abstract-maker, SPECS_CHECKED = 2026-12-08).
 */

import { readFileSync, statSync } from 'node:fs';

export const SPECS_CHECKED = '2026-12-08';
export const MCP_ENDPOINT = 'https://scidrawai.com/api/mcp';

const ACS_URL =
  'https://pubsapp.acs.org/paragonplus/submission/toc_abstract_graphics_guidelines.pdf';

export const JOURNAL_SPECS = [
  {
    id: 'elsevier',
    publisher: 'Elsevier',
    appliesTo:
      'Elsevier journals, unless the journal’s own guide for authors differs',
    verified: true,
    size: 'At least 1328 × 531 px (w × h), ratio 500 : 200',
    pixels: { w: 1328, h: 531, rule: 'min' },
    ratio: 2.5,
    minDpi: 300,
    formats: ['TIFF', 'EPS', 'PDF', 'MS Office'],
    formatsPreferred: true,
    text: 'No extra text, outline or synopsis. Every label must be inside the image.',
    fonts: 'Times, Arial, Courier or Symbol',
    display: { w: 500, h: 200 },
    notes: [
      'Shown on ScienceDirect scaled into a 500 × 200 px window.',
      'Read top to bottom or left to right, with a clear start and end.',
      'No “graphical abstract” heading and no unnecessary white space.',
      'Use a dedicated scientific illustration tool, not ChatGPT, DALL-E or Midjourney, on a plan that licenses publication, and name the tool in the caption.',
    ],
    url: 'https://www.elsevier.com/researcher/author/tools-and-resources/graphical-abstract',
    policyUrl:
      'https://www.elsevier.com/about/policies-and-standards/generative-ai-policies-for-journals',
  },
  {
    id: 'mdpi',
    publisher: 'MDPI',
    appliesTo: 'All MDPI journals',
    verified: true,
    size: 'At least 1100 × 560 px (w × h)',
    pixels: { w: 1100, h: 560, rule: 'min' },
    formats: ['PNG', 'JPEG', 'TIFF'],
    text: 'Avoid large blocks of text and large blank spaces.',
    fonts: 'Times, Arial, Courier, Helvetica, Ubuntu or Calibri',
    notes: [
      'Must not be the same as a figure in the paper, a stack of sub-figures, or the text abstract plus a picture.',
      'Original, unpublished artwork; no copyrighted material, trademarks, stamps or currency.',
      'Shown online only; usually absent from the PDF.',
    ],
    url: 'https://www.mdpi.com/authors/layout',
  },
  {
    id: 'ieee',
    publisher: 'IEEE',
    appliesTo: 'IEEE journals that publish graphical abstracts',
    verified: true,
    size: '660 × 295 px',
    pixels: { w: 660, h: 295, rule: 'exact' },
    ratio: 660 / 295,
    minDpi: 300,
    formats: [
      'JPG',
      'TIF',
      'PNG',
      'GIF',
      'DOC',
      'DOCX',
      'PDF',
      'PS',
      'EPS',
      'BMP',
    ],
    maxFileKb: 45,
    text: 'Labels only; no sentences or paragraphs. Include a caption.',
    fonts: 'Sans serif, such as Arial, Helvetica or Verdana, 16 px or larger',
    minText: { px: 16 },
    notes: [
      'Peer reviewed with the article; upload it at submission.',
      'Text contrast at least 4.5 : 1 (WCAG).',
      'Converted to JPG for publication; name the file “gagraphic”.',
    ],
    url: 'https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/prepare-supplementary-materials/#graphicalabstract',
  },
  {
    id: 'acs',
    publisher: 'ACS (TOC / abstract graphic)',
    appliesTo: 'ACS journals',
    verified: true,
    size: 'Fits in 3.25 × 1.75 in (8.25 × 4.45 cm) at actual size',
    maxCm: { w: 8.25, h: 4.45 },
    minDpi: 300,
    formats: ['TIF (300 dpi colour, 1200 dpi black and white)', 'EPS (RGB)'],
    text: 'Labels for compounds, reaction arrows and diagrams; avoid long phrases.',
    fonts: 'Sans serif such as Helvetica, 8 pt preferred, never below 6 pt',
    minText: { pt: 6 },
    notes: [
      'Entirely original, unpublished artwork created by one of the coauthors.',
      'No photographs or caricatures of people, no logos or trademarked items.',
      'Avoid a graphic that already appears in the manuscript.',
      'Label it “For Table of Contents Only” on the last page of the manuscript.',
    ],
    url: ACS_URL,
  },
  {
    id: 'rsc-advances',
    publisher: 'RSC Advances (table of contents entry)',
    appliesTo: 'RSC Advances; other RSC journals publish their own guide',
    verified: true,
    size: 'At most 8 cm wide × 4 cm high; use the full space',
    maxCm: { w: 8, h: 4 },
    minDpi: 600,
    formats: ['TIFF'],
    text: '1–2 sentences, at most 250 characters, supplied as editable text. Not a caption of the image.',
    notes: [
      'Submitted at the revision stage.',
      'Original artwork by one of the co-authors; preferably not reused in the article.',
      'If AI tools helped, confirm they were trained on fully licensed data and the licence allows commercial reuse.',
      'Avoid complex schematics, spectra, logos and brand names.',
    ],
    url: 'https://www.rsc.org/publishing/publish-with-us/publish-a-journal-article/rsc-advances',
  },
  {
    id: 'cell',
    publisher: 'Cell Press',
    appliesTo: 'Cell and Cell Press journals',
    verified: false,
    url: 'https://www.cell.com/information-for-authors/graphical-abstract',
  },
  {
    id: 'wiley',
    publisher: 'Wiley',
    appliesTo: 'Each Wiley journal sets its own table-of-contents graphic',
    verified: false,
    url: 'https://authors.wiley.com/',
  },
  {
    id: 'springer-nature',
    publisher: 'Springer Nature',
    appliesTo: 'Journals that ask for a graphical abstract',
    verified: false,
    url: 'https://www.springernature.com/gp/authors/publish-an-article',
  },
  {
    id: 'taylor-francis',
    publisher: 'Taylor & Francis',
    appliesTo: 'Journals that ask for a graphical abstract',
    verified: false,
    url: 'https://authorservices.taylorandfrancis.com/',
  },
  {
    id: 'frontiers',
    publisher: 'Frontiers',
    appliesTo: 'Frontiers journals',
    verified: false,
    url: 'https://www.frontiersin.org/guidelines/author-guidelines',
  },
];

export const VERIFIED_SPECS = JOURNAL_SPECS.filter((s) => s.verified);

export function getSpec(id) {
  if (!id) return undefined;
  const normalized = String(id).trim().toLowerCase();
  return JOURNAL_SPECS.find((s) => s.id === normalized);
}

export function specRatio(spec) {
  if (spec.ratio) return spec.ratio;
  if (spec.maxCm) return spec.maxCm.w / spec.maxCm.h;
  return undefined;
}

function u16(b, o, le) {
  return le ? b[o] | (b[o + 1] << 8) : (b[o] << 8) | b[o + 1];
}

function u32(b, o, le) {
  const v = le
    ? b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)
    : (b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3];
  return v >>> 0;
}

function roundDpi(value) {
  return Math.round(value * 10) / 10;
}

function parseTiff(b, start) {
  if (start + 8 > b.length) return {};
  const le = b[start] === 0x49;
  const ifd = start + u32(b, start + 4, le);
  if (ifd + 2 > b.length) return {};
  const count = u16(b, ifd, le);
  let width;
  let height;
  let xres;
  let unit = 2;
  for (let i = 0; i < count; i++) {
    const e = ifd + 2 + i * 12;
    if (e + 12 > b.length) break;
    const tag = u16(b, e, le);
    const type = u16(b, e + 2, le);
    const value = type === 3 ? u16(b, e + 8, le) : u32(b, e + 8, le);
    if (tag === 256) width = value;
    else if (tag === 257) height = value;
    else if (tag === 296) unit = value;
    else if (tag === 282 && type === 5) {
      const at = start + u32(b, e + 8, le);
      if (at + 8 <= b.length) {
        const den = u32(b, at + 4, le);
        if (den) xres = u32(b, at, le) / den;
      }
    }
  }
  let dpi;
  if (xres && unit === 2) dpi = roundDpi(xres);
  else if (xres && unit === 3) dpi = roundDpi(xres * 2.54);
  return { width, height, dpi };
}

function parsePng(b) {
  const meta = {
    format: 'png',
    width: u32(b, 16, false),
    height: u32(b, 20, false),
  };
  let o = 8;
  while (o + 8 <= b.length) {
    const len = u32(b, o, false);
    const type = String.fromCharCode(b[o + 4], b[o + 5], b[o + 6], b[o + 7]);
    if (type === 'pHYs' && o + 17 <= b.length) {
      const ppu = u32(b, o + 8, false);
      if (b[o + 16] === 1) meta.dpi = roundDpi(ppu * 0.0254);
    }
    if (type === 'IDAT' || type === 'IEND') break;
    o += 12 + len;
  }
  return meta;
}

function parseJpeg(b) {
  const meta = { format: 'jpeg' };
  let o = 2;
  while (o + 4 <= b.length) {
    if (b[o] !== 0xff) {
      o++;
      continue;
    }
    const marker = b[o + 1];
    if (
      marker === 0xd8 ||
      marker === 0x01 ||
      (marker >= 0xd0 && marker <= 0xd7)
    ) {
      o += 2;
      continue;
    }
    const len = u16(b, o + 2, false);
    const seg = o + 4;
    if (marker === 0xe0 && b[seg] === 0x4a && b[seg + 1] === 0x46) {
      const units = b[seg + 7];
      const x = u16(b, seg + 8, false);
      if (units === 1 && x > 1) meta.dpi = x;
      else if (units === 2 && x > 1) meta.dpi = roundDpi(x * 2.54);
    } else if (
      marker === 0xe1 &&
      b[seg] === 0x45 &&
      b[seg + 1] === 0x78 &&
      b[seg + 2] === 0x69 &&
      b[seg + 3] === 0x66
    ) {
      const exif = parseTiff(b, seg + 6);
      if (exif.dpi && !meta.dpi) meta.dpi = exif.dpi;
    } else if (
      marker >= 0xc0 &&
      marker <= 0xcf &&
      marker !== 0xc4 &&
      marker !== 0xc8 &&
      marker !== 0xcc
    ) {
      meta.height = u16(b, seg + 1, false);
      meta.width = u16(b, seg + 3, false);
      break;
    }
    o += 2 + len;
  }
  return meta;
}

export function parseImageHeader(b) {
  if (b.length >= 24 && b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e) {
    return parsePng(b);
  }
  if (b.length >= 4 && b[0] === 0xff && b[1] === 0xd8) return parseJpeg(b);
  if (
    b.length >= 8 &&
    ((b[0] === 0x49 && b[1] === 0x49 && b[2] === 0x2a) ||
      (b[0] === 0x4d && b[1] === 0x4d && b[3] === 0x2a))
  ) {
    return { format: 'tiff', ...parseTiff(b, 0) };
  }
  if (b.length >= 10 && b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46) {
    return { format: 'gif', width: u16(b, 6, true), height: u16(b, 8, true) };
  }
  if (b.length >= 26 && b[0] === 0x42 && b[1] === 0x4d) {
    return {
      format: 'bmp',
      width: u32(b, 18, true),
      height: Math.abs(u32(b, 22, true) | 0),
    };
  }
  if (
    b.length >= 12 &&
    String.fromCharCode(b[8], b[9], b[10], b[11]) === 'WEBP'
  ) {
    return { format: 'webp' };
  }
  return { format: 'unknown' };
}

const FORMAT_NAMES = {
  png: ['PNG'],
  jpeg: ['JPG', 'JPEG'],
  tiff: ['TIF', 'TIFF'],
  gif: ['GIF'],
  webp: ['WEBP'],
  bmp: ['BMP'],
  unknown: [],
};

function formatAccepted(format, accepted) {
  const names = FORMAT_NAMES[format] || [];
  return accepted.some((item) =>
    names.some((name) => item.toUpperCase().startsWith(name))
  );
}

export function effectiveDpi(width, height, box) {
  const ratio = width / height;
  const printedCm = Math.min(box.w, box.h * ratio);
  return Math.round(width / (printedCm / 2.54));
}

export function minLabelPx(spec, width, height) {
  if (spec.minText && 'px' in spec.minText && spec.pixels) {
    return Math.ceil(spec.minText.px * (width / spec.pixels.w));
  }
  if (spec.minText && 'pt' in spec.minText && spec.maxCm) {
    const dpi = effectiveDpi(width, height, spec.maxCm);
    return Math.ceil((spec.minText.pt / 72) * dpi);
  }
  if (spec.display) {
    const scale = Math.min(spec.display.w / width, spec.display.h / height);
    return Math.ceil(8 / scale);
  }
  return undefined;
}

export function checkAgainstSpec(meta, spec, fileBytes) {
  const out = [];
  const w = meta.width;
  const h = meta.height;

  if (spec.formats) {
    const ok = formatAccepted(meta.format, spec.formats);
    const name =
      meta.format === 'unknown' ? 'This format' : meta.format.toUpperCase();
    out.push({
      id: 'format',
      status: ok ? 'pass' : spec.formatsPreferred ? 'warn' : 'fail',
      label: 'File format',
      detail: ok
        ? `${meta.format.toUpperCase()} is accepted.`
        : spec.formatsPreferred
          ? `${name} is not one of the preferred formats (${spec.formats.join(', ')}). Export one of those unless your journal says otherwise.`
          : `${name} is not on the list. Accepted: ${spec.formats.join(', ')}.`,
    });
  }

  if (!w || !h) {
    out.push({
      id: 'pixels',
      status: 'info',
      label: 'Pixel size',
      detail: 'Could not read the pixel size from this file.',
    });
    return out;
  }

  if (spec.pixels) {
    const { w: sw, h: sh, rule } = spec.pixels;
    let status;
    let detail;
    if (rule === 'min') {
      status = w >= sw && h >= sh ? 'pass' : 'fail';
      detail =
        status === 'pass'
          ? `${w} × ${h} px meets the minimum of ${sw} × ${sh} px.`
          : `${w} × ${h} px is below the minimum of ${sw} × ${sh} px. Export it larger; do not upscale a small raster.`;
    } else if (w === sw && h === sh) {
      status = 'pass';
      detail = `${w} × ${h} px is exactly the required size.`;
    } else {
      status = 'warn';
      detail = `${w} × ${h} px; the guide asks for ${sw} × ${sh} px. Resize to exactly that before you upload.`;
    }
    out.push({ id: 'pixels', status, label: 'Pixel size', detail });
  } else {
    out.push({
      id: 'pixels',
      status: 'info',
      label: 'Pixel size',
      detail: `${w} × ${h} px.`,
    });
  }

  const ratio = specRatio(spec);
  if (ratio) {
    const actual = w / h;
    const off = Math.abs(actual - ratio) / ratio;
    const status = off <= 0.03 ? 'pass' : off <= 0.1 ? 'warn' : 'fail';
    const box = spec.maxCm ? 'printed box' : 'required shape';
    out.push({
      id: 'ratio',
      status,
      label: 'Shape',
      detail:
        status === 'pass'
          ? `Width ÷ height is ${actual.toFixed(2)}, matching the ${box} (${ratio.toFixed(2)}).`
          : `Width ÷ height is ${actual.toFixed(2)}; the ${box} is ${ratio.toFixed(2)}. ${spec.maxCm ? 'The image will not fill the space.' : 'It will be scaled with empty bands or cropped.'}`,
    });
  }

  if (spec.maxCm && spec.minDpi) {
    const dpi = effectiveDpi(w, h, spec.maxCm);
    out.push({
      id: 'dpi',
      status: dpi >= spec.minDpi ? 'pass' : 'fail',
      label: 'Resolution at print size',
      detail: `Filling ${spec.maxCm.w} × ${spec.maxCm.h} cm gives about ${dpi} dpi; the guide asks for ${spec.minDpi} dpi${dpi >= spec.minDpi ? '.' : '. Export more pixels.'}`,
    });
  } else if (spec.minDpi) {
    if (meta.dpi === undefined) {
      out.push({
        id: 'dpi',
        status: 'info',
        label: 'Resolution tag',
        detail: `The file stores no dpi value. The guide asks for ${spec.minDpi} dpi; save it with a ${spec.minDpi} dpi tag if the system checks it.`,
      });
    } else {
      const ok = meta.dpi >= spec.minDpi;
      out.push({
        id: 'dpi',
        status: ok ? 'pass' : 'warn',
        label: 'Resolution tag',
        detail: ok
          ? `Tagged ${meta.dpi} dpi; the guide asks for ${spec.minDpi} dpi.`
          : `Tagged ${meta.dpi} dpi; the guide asks for ${spec.minDpi} dpi. The pixel size is what counts on screen, but change the tag so a submission check does not reject it.`,
      });
    }
  }

  if (spec.maxFileKb && fileBytes !== undefined) {
    const kb = Math.round(fileBytes / 1024);
    out.push({
      id: 'filesize',
      status: kb <= spec.maxFileKb ? 'pass' : 'warn',
      label: 'File size',
      detail: `${kb} KB; recommended under ${spec.maxFileKb} KB.`,
    });
  }

  const label = minLabelPx(spec, w, h);
  if (label) {
    const basis =
      spec.display && !spec.minText
        ? ' (our rule of thumb: about 8 px once the journal shrinks it to its online window)'
        : '';
    out.push({
      id: 'text',
      status: 'info',
      label: 'Smallest label',
      detail: `Keep every letter at least ${label} px tall in this file${basis}.`,
    });
  }

  return out;
}

export function checkFile(filePath, spec) {
  const bytes = new Uint8Array(readFileSync(filePath));
  const size = statSync(filePath).size;
  const meta = parseImageHeader(bytes);
  const checks = checkAgainstSpec(meta, spec, size);
  return { meta, checks, fileBytes: size };
}

function toLinear(c) {
  const v = c / 255;
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
}

export function rgbToLab(r, g, b) {
  const R = toLinear(r);
  const G = toLinear(g);
  const B = toLinear(b);
  const x = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047;
  const y = 0.2126 * R + 0.7152 * G + 0.0722 * B;
  const z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883;
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  return {
    l: 116 * f(y) - 16,
    a: 500 * (f(x) - f(y)),
    b: 200 * (f(y) - f(z)),
  };
}

function hex(r, g, b) {
  return `#${[r, g, b].map((v) => v.toString(16).padStart(2, '0')).join('')}`;
}

export function grayscaleClashes(rgba, options = {}) {
  const minShare = options.minShare ?? 0.01;
  const maxColours = options.maxColours ?? 8;
  const buckets = new Map();
  let total = 0;
  for (let i = 0; i < rgba.length; i += 4) {
    if (rgba[i + 3] < 128) continue;
    const r = rgba[i];
    const g = rgba[i + 1];
    const b = rgba[i + 2];
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    if (min > 235 || max < 30) continue;
    total++;
    const key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4);
    const bk = buckets.get(key);
    if (bk) {
      bk.n++;
      bk.r += r;
      bk.g += g;
      bk.b += b;
    } else buckets.set(key, { n: 1, r, g, b });
  }
  if (total === 0) return { colours: [], clashes: [] };

  const main = [...buckets.values()]
    .filter((bk) => bk.n / total >= minShare)
    .sort((x, y) => y.n - x.n)
    .map((bk) => {
      const r = Math.round(bk.r / bk.n);
      const g = Math.round(bk.g / bk.n);
      const b = Math.round(bk.b / bk.n);
      return { hex: hex(r, g, b), lab: rgbToLab(r, g, b) };
    });

  const distinct = [];
  for (const colour of main) {
    const same = distinct.some(
      (d) =>
        Math.hypot(
          d.lab.l - colour.lab.l,
          d.lab.a - colour.lab.a,
          d.lab.b - colour.lab.b
        ) < 12
    );
    if (!same) distinct.push(colour);
    if (distinct.length >= maxColours) break;
  }

  const clashes = [];
  for (let i = 0; i < distinct.length; i++) {
    for (let j = i + 1; j < distinct.length; j++) {
      const x = distinct[i].lab;
      const y = distinct[j].lab;
      const chroma = Math.hypot(x.a - y.a, x.b - y.b);
      const gap = Math.abs(x.l - y.l);
      if (chroma > 25 && gap < 10) {
        clashes.push({
          a: distinct[i].hex,
          b: distinct[j].hex,
          lightnessGap: Math.round(gap),
        });
      }
    }
  }
  return { colours: distinct.map((d) => d.hex), clashes };
}

export function grayscaleCheck(result) {
  if (result.colours.length < 2) {
    return {
      id: 'grayscale',
      status: 'pass',
      label: 'Grayscale',
      detail:
        'One main colour besides black and white, so nothing merges in grey.',
    };
  }
  if (result.clashes.length === 0) {
    return {
      id: 'grayscale',
      status: 'pass',
      label: 'Grayscale',
      detail: `Your ${result.colours.length} main colours stay apart in grey.`,
    };
  }
  const pairs = result.clashes
    .slice(0, 3)
    .map((p) => `${p.a} and ${p.b}`)
    .join('; ');
  return {
    id: 'grayscale',
    status: 'warn',
    label: 'Grayscale',
    detail: `${result.clashes.length} colour pair${result.clashes.length > 1 ? 's turn' : ' turns'} into nearly the same grey (${pairs}). Make one lighter or darker, or add a label or pattern.`,
  };
}

export function getMcpClientConfigs(endpoint = MCP_ENDPOINT) {
  const url = endpoint.replace(/\/$/, '');
  return {
    'claude-code': {
      label: 'Claude Code',
      note: 'Add the remote Streamable HTTP server in one command.',
      config: `claude mcp add --transport http scidrawai ${url}`,
    },
    'claude-desktop': {
      label: 'Claude Desktop',
      note: 'Add this entry under mcpServers in your Claude Desktop config file (via mcp-remote if your client version expects stdio).',
      config: JSON.stringify(
        {
          mcpServers: {
            scidrawai: {
              command: 'npx',
              args: ['-y', 'mcp-remote', url],
            },
          },
        },
        null,
        2
      ),
    },
    cursor: {
      label: 'Cursor',
      note: 'Save to .cursor/mcp.json in your project or global Cursor MCP settings.',
      config: JSON.stringify(
        {
          mcpServers: {
            scidrawai: {
              url,
            },
          },
        },
        null,
        2
      ),
    },
    codex: {
      label: 'Codex CLI',
      note: 'Add this block to ~/.codex/config.toml.',
      config: `[mcp_servers.scidrawai]\nurl = "${url}"`,
    },
    curl: {
      label: 'HTTP / cURL',
      note: 'List all available tools directly over JSON-RPC 2.0.',
      config: `curl -sS -X POST ${url} \\\n  -H 'content-type: application/json' \\\n  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'`,
    },
  };
}
