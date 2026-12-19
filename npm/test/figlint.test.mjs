import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import {
  JOURNAL_SPECS,
  MCP_ENDPOINT,
  SPECS_CHECKED,
  VERIFIED_SPECS,
  checkAgainstSpec,
  effectiveDpi,
  getMcpClientConfigs,
  getSpec,
  grayscaleCheck,
  grayscaleClashes,
  parseImageHeader,
} from '../lib/figlint.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const CLI = join(__dirname, '..', 'bin', 'figlint.js');
const PKG_VERSION = JSON.parse(
  readFileSync(join(__dirname, '..', 'package.json'), 'utf8')
).version;

function makePng(w, h, dpi = 300) {
  const buf = Buffer.alloc(8 + 25 + 21 + 12);
  // Signature
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]).copy(buf, 0);
  // IHDR
  buf.writeUInt32BE(13, 8);
  buf.write('IHDR', 12, 'ascii');
  buf.writeUInt32BE(w, 16);
  buf.writeUInt32BE(h, 20);
  buf[24] = 8;
  buf[25] = 2;
  // pHYs
  const ppm = Math.round(dpi / 0.0254);
  buf.writeUInt32BE(9, 33);
  buf.write('pHYs', 37, 'ascii');
  buf.writeUInt32BE(ppm, 41);
  buf.writeUInt32BE(ppm, 45);
  buf[49] = 1;
  // IEND
  buf.writeUInt32BE(0, 54);
  buf.write('IEND', 58, 'ascii');
  return buf;
}

function makeJpeg(w, h, dpi = 300) {
  const buf = Buffer.alloc(2 + 18 + 11);
  // SOI
  buf[0] = 0xff;
  buf[1] = 0xd8;
  // APP0 JFIF
  buf[2] = 0xff;
  buf[3] = 0xe0;
  buf.writeUInt16BE(16, 4);
  buf.write('JFIF\0', 6, 'ascii');
  buf[11] = 1;
  buf[12] = 2;
  buf[13] = 1; // dots per inch
  buf.writeUInt16BE(dpi, 14);
  buf.writeUInt16BE(dpi, 16);
  // SOF0
  buf[20] = 0xff;
  buf[21] = 0xc0;
  buf.writeUInt16BE(9, 22);
  buf[24] = 8;
  buf.writeUInt16BE(h, 25);
  buf.writeUInt16BE(w, 27);
  buf[29] = 3;
  return buf;
}

function makeTiff(w, h, dpi = 600, littleEndian = true) {
  const buf = Buffer.alloc(66);
  const w16 = (v, o) =>
    littleEndian ? buf.writeUInt16LE(v, o) : buf.writeUInt16BE(v, o);
  const w32 = (v, o) =>
    littleEndian ? buf.writeUInt32LE(v, o) : buf.writeUInt32BE(v, o);

  buf.write(littleEndian ? 'II' : 'MM', 0, 'ascii');
  w16(42, 2);
  w32(8, 4); // IFD at offset 8
  w16(4, 8); // 4 entries

  // Tag 256: ImageWidth (LONG)
  w16(256, 10);
  w16(4, 12);
  w32(1, 14);
  w32(w, 18);

  // Tag 257: ImageLength (LONG)
  w16(257, 22);
  w16(4, 24);
  w32(1, 26);
  w32(h, 30);

  // Tag 282: XResolution (RATIONAL -> offset 58)
  w16(282, 34);
  w16(5, 36);
  w32(1, 38);
  w32(58, 42);

  // Tag 296: ResolutionUnit (SHORT, 2 = inches)
  w16(296, 46);
  w16(3, 48);
  w32(1, 50);
  w16(2, 54);

  // Rational at offset 58: dpi / 1
  w32(dpi, 58);
  w32(1, 62);
  return buf;
}

function runCli(args) {
  try {
    const stdout = execFileSync(process.execPath, [CLI, ...args], {
      encoding: 'utf8',
    });
    return { status: 0, stdout, stderr: '' };
  } catch (err) {
    return {
      status: err.status ?? 1,
      stdout: String(err.stdout ?? ''),
      stderr: String(err.stderr ?? ''),
    };
  }
}

describe('specs registry', () => {
  it('exposes 5 verified and 5 unverified specs matching SPECS_CHECKED', () => {
    assert.equal(SPECS_CHECKED, '2026-12-08');
    assert.equal(JOURNAL_SPECS.length, 10);
    assert.equal(VERIFIED_SPECS.length, 5);
    assert.deepEqual(
      VERIFIED_SPECS.map((s) => s.id),
      ['elsevier', 'mdpi', 'ieee', 'acs', 'rsc-advances']
    );
    for (const id of ['cell', 'wiley', 'springer-nature', 'taylor-francis', 'frontiers']) {
      const s = getSpec(id);
      assert.ok(s);
      assert.equal(s.verified, false);
      assert.ok(s.url.startsWith('https://'));
    }
  });
});

describe('binary header parsing', () => {
  it('parses PNG dimensions and pHYs DPI', () => {
    const meta = parseImageHeader(makePng(1500, 600, 300));
    assert.equal(meta.format, 'png');
    assert.equal(meta.width, 1500);
    assert.equal(meta.height, 600);
    assert.ok(Math.abs(meta.dpi - 300) <= 0.5);
  });

  it('parses JPEG dimensions and JFIF DPI', () => {
    const meta = parseImageHeader(makeJpeg(660, 295, 300));
    assert.equal(meta.format, 'jpeg');
    assert.equal(meta.width, 660);
    assert.equal(meta.height, 295);
    assert.equal(meta.dpi, 300);
  });

  it('parses little-endian and big-endian TIFF headers', () => {
    for (const le of [true, false]) {
      const meta = parseImageHeader(makeTiff(1890, 945, 600, le));
      assert.equal(meta.format, 'tiff');
      assert.equal(meta.width, 1890);
      assert.equal(meta.height, 945);
      assert.equal(meta.dpi, 600);
    }
  });

  it('parses GIF, BMP, and detects WebP', () => {
    const gif = Buffer.alloc(10);
    gif.write('GIF89a', 0, 'ascii');
    gif.writeUInt16LE(320, 6);
    gif.writeUInt16LE(200, 8);
    assert.deepEqual(parseImageHeader(gif), { format: 'gif', width: 320, height: 200 });

    const bmp = Buffer.alloc(26);
    bmp.write('BM', 0, 'ascii');
    bmp.writeUInt32LE(400, 18);
    bmp.writeInt32LE(-300, 22);
    assert.deepEqual(parseImageHeader(bmp), { format: 'bmp', width: 400, height: 300 });

    const webp = Buffer.from('RIFF\0\0\0\0WEBP');
    assert.deepEqual(parseImageHeader(webp), { format: 'webp' });
  });
});

describe('checkAgainstSpec', () => {
  it('passes valid Elsevier 1500x600 300dpi TIFF', () => {
    const checks = checkAgainstSpec(
      { format: 'tiff', width: 1500, height: 600, dpi: 300 },
      getSpec('elsevier')
    );
    assert.equal(checks.some((c) => c.status === 'fail'), false);
    assert.equal(checks.find((c) => c.id === 'format')?.status, 'pass');
    assert.equal(checks.find((c) => c.id === 'pixels')?.status, 'pass');
  });

  it('fails undersized Elsevier image and warns on PNG preferred format', () => {
    const checks = checkAgainstSpec(
      { format: 'png', width: 600, height: 300, dpi: 150 },
      getSpec('elsevier')
    );
    assert.equal(checks.find((c) => c.id === 'format')?.status, 'warn');
    assert.equal(checks.find((c) => c.id === 'pixels')?.status, 'fail');
    assert.equal(checks.find((c) => c.id === 'dpi')?.status, 'warn');
  });

  it('checks IEEE exact size and 45 KB warning', () => {
    const ok = checkAgainstSpec(
      { format: 'jpeg', width: 660, height: 295, dpi: 300 },
      getSpec('ieee'),
      30 * 1024
    );
    assert.equal(ok.find((c) => c.id === 'pixels')?.status, 'pass');
    assert.equal(ok.find((c) => c.id === 'filesize')?.status, 'pass');

    const big = checkAgainstSpec(
      { format: 'jpeg', width: 660, height: 295, dpi: 300 },
      getSpec('ieee'),
      80 * 1024
    );
    assert.equal(big.find((c) => c.id === 'filesize')?.status, 'warn');
  });

  it('checks ACS and RSC Advances effective print DPI', () => {
    assert.ok(effectiveDpi(1890, 945, { w: 8, h: 4 }) >= 600);
    const rscPass = checkAgainstSpec(
      { format: 'tiff', width: 1890, height: 945, dpi: 600 },
      getSpec('rsc-advances')
    );
    assert.equal(rscPass.some((c) => c.status === 'fail'), false);

    const rscFail = checkAgainstSpec(
      { format: 'png', width: 800, height: 400 },
      getSpec('rsc-advances')
    );
    assert.equal(rscFail.find((c) => c.id === 'format')?.status, 'fail');
    assert.equal(rscFail.find((c) => c.id === 'dpi')?.status, 'fail');

    const acsPass = checkAgainstSpec(
      { format: 'tiff', width: 1000, height: 540, dpi: 300 },
      getSpec('acs')
    );
    assert.equal(acsPass.find((c) => c.id === 'dpi')?.status, 'pass');
  });
});

describe('grayscale clashes', () => {
  it('flags distinct bright hues with similar lightness', () => {
    // Half red (#cc3333), half green (#339933) -> close Lab lightness
    const pixels = new Uint8Array(200 * 4);
    for (let i = 0; i < 100; i++) {
      pixels.set([200, 50, 50, 255], i * 4);
    }
    for (let i = 100; i < 200; i++) {
      pixels.set([30, 145, 30, 255], i * 4);
    }
    const res = grayscaleClashes(pixels);
    assert.equal(res.colours.length, 2);
    assert.ok(res.clashes.length >= 1);
    assert.equal(grayscaleCheck(res).status, 'warn');
  });
});

describe('CLI integration', () => {
  it('prints specs and all specs JSON', () => {
    const plain = runCli(['specs']);
    assert.equal(plain.status, 0);
    assert.match(plain.stdout, /elsevier/);
    assert.match(plain.stdout, /rsc-advances/);

    const allJson = runCli(['specs', '--all', '--json']);
    assert.equal(allJson.status, 0);
    const parsed = JSON.parse(allJson.stdout);
    assert.equal(parsed.specsChecked, '2026-12-08');
    assert.equal(parsed.specs.length, 10);
  });

  it('prints mcp-config for cursor and claude-code', () => {
    assert.equal(MCP_ENDPOINT, 'https://scidrawai.com/api/mcp');
    assert.ok(getMcpClientConfigs().cursor.config.includes(MCP_ENDPOINT));

    const cursor = runCli(['mcp-config', 'cursor']);
    assert.equal(cursor.status, 0);
    assert.ok(cursor.stdout.includes(MCP_ENDPOINT));

    const cc = runCli(['mcp-config', 'claude-code', '--json']);
    assert.equal(cc.status, 0);
    const parsed = JSON.parse(cc.stdout);
    assert.equal(parsed.endpoint, MCP_ENDPOINT);
    assert.ok(parsed.config.includes('claude mcp add'));
  });

  it('returns exit 0 on pass, 1 on fail, and 2 on invalid/unverified/missing', () => {
    const dir = mkdtempSync(join(tmpdir(), 'figlint-test-'));
    try {
      const goodTiff = join(dir, 'ok.tif');
      const smallPng = join(dir, 'small.png');
      writeFileSync(goodTiff, makeTiff(1890, 945, 600, true));
      writeFileSync(smallPng, makePng(500, 200, 72));

      const ok = runCli(['check', goodTiff, '-j', 'rsc-advances', '--json']);
      assert.equal(ok.status, 0);
      assert.equal(JSON.parse(ok.stdout).passed, true);

      const fail = runCli(['check', smallPng, '--journal', 'elsevier', '--json']);
      assert.equal(fail.status, 1);
      assert.equal(JSON.parse(fail.stdout).passed, false);

      assert.equal(runCli(['check', goodTiff, '--journal', 'cell']).status, 2);
      assert.equal(runCli(['check', join(dir, 'nope.png'), '--journal', 'elsevier']).status, 2);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it('supports --version and --help', () => {
    assert.equal(runCli(['--version']).stdout.trim(), PKG_VERSION);
    assert.match(runCli(['--help']).stdout, /mcp-config/);
  });
});
