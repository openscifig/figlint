#!/usr/bin/env node

import { existsSync, readFileSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  JOURNAL_SPECS,
  MCP_ENDPOINT,
  SPECS_CHECKED,
  VERIFIED_SPECS,
  checkFile,
  getMcpClientConfigs,
  getSpec,
} from '../lib/figlint.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const pkg = JSON.parse(
  readFileSync(join(__dirname, '..', 'package.json'), 'utf8')
);

function printHelp() {
  console.log(`figlint v${pkg.version} — Pre-submission graphical abstract checker & MCP config helper

Usage:
  figlint specs [--all] [--json]
  figlint check <file> --journal <id> [--json]
  figlint mcp-config [claude-code|claude-desktop|cursor|codex|curl|all] [--json]
  figlint --version | -v
  figlint --help | -h

Verified publisher ids (checked ${SPECS_CHECKED}):
  ${VERIFIED_SPECS.map((s) => s.id).join(', ')}

Free MCP server (no API key): ${MCP_ENDPOINT}
Web checker (zero upload):    https://scidrawai.com/tools/graphical-abstract-maker`);
}

function cmdSpecs(args) {
  let showAll = false;
  let asJson = false;
  for (const a of args) {
    if (a === '--all') showAll = true;
    else if (a === '--json') asJson = true;
    else {
      console.error(`Unknown option for 'specs': ${a}`);
      return 2;
    }
  }
  const items = showAll ? JOURNAL_SPECS : VERIFIED_SPECS;
  if (asJson) {
    console.log(
      JSON.stringify({ specsChecked: SPECS_CHECKED, specs: items }, null, 2)
    );
  } else {
    console.log(`Publisher specs (checked ${SPECS_CHECKED}):`);
    for (const s of items) {
      const tag = s.verified ? 'verified' : 'link only';
      const size = s.size ? ` — ${s.size}` : '';
      console.log(`  ${s.id.padEnd(16)} [${tag}] ${s.publisher}${size}`);
    }
  }
  return 0;
}

function cmdCheck(args) {
  let filePath;
  let journal;
  let asJson = false;
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--json') {
      asJson = true;
    } else if (a === '--journal' || a === '-j') {
      journal = args[++i];
      if (!journal) {
        console.error(`Missing value for ${a}`);
        return 2;
      }
    } else if (a.startsWith('--journal=')) {
      journal = a.slice('--journal='.length);
    } else if (a.startsWith('-')) {
      console.error(`Unknown option for 'check': ${a}`);
      return 2;
    } else if (!filePath) {
      filePath = a;
    } else {
      console.error(`Unexpected argument: ${a}`);
      return 2;
    }
  }

  if (!filePath || !journal) {
    console.error('Usage: figlint check <file> --journal <id> [--json]');
    return 2;
  }

  const spec = getSpec(journal);
  if (!spec) {
    const valid = JOURNAL_SPECS.map((s) => s.id).join(', ');
    console.error(`Unknown publisher id '${journal}'. Known ids: ${valid}`);
    return 2;
  }
  if (!spec.verified) {
    console.error(
      `No numeric rule verified for '${spec.id}' yet. See official guide: ${spec.url}`
    );
    return 2;
  }
  if (!existsSync(filePath)) {
    console.error(`File not found: ${filePath}`);
    return 2;
  }

  const { meta, checks, fileBytes } = checkFile(filePath, spec);
  const hasFail = checks.some((c) => c.status === 'fail');

  if (asJson) {
    console.log(
      JSON.stringify(
        {
          file: filePath,
          fileBytes,
          journal: spec.id,
          publisher: spec.publisher,
          specsChecked: SPECS_CHECKED,
          meta,
          checks,
          passed: !hasFail,
        },
        null,
        2
      )
    );
  } else {
    console.log(
      `${basename(filePath)} — ${spec.publisher} (checked ${SPECS_CHECKED})`
    );
    for (const c of checks) {
      console.log(`  [${c.status.toUpperCase().padEnd(4)}] ${c.label}: ${c.detail}`);
    }
    console.log(`Result: ${hasFail ? 'FAIL' : 'PASS'}`);
  }
  return hasFail ? 1 : 0;
}

function cmdMcpConfig(args) {
  let target = 'all';
  let asJson = false;
  for (const a of args) {
    if (a === '--json') asJson = true;
    else if (a.startsWith('-')) {
      console.error(`Unknown option for 'mcp-config': ${a}`);
      return 2;
    } else {
      target = a.toLowerCase();
    }
  }
  const configs = getMcpClientConfigs(MCP_ENDPOINT);
  if (target !== 'all' && !(target in configs)) {
    console.error(
      `Unknown client '${target}'. Valid options: ${Object.keys(configs).join(', ')}, all`
    );
    return 2;
  }
  if (asJson) {
    const payload =
      target === 'all'
        ? { endpoint: MCP_ENDPOINT, clients: configs }
        : { endpoint: MCP_ENDPOINT, client: target, ...configs[target] };
    console.log(JSON.stringify(payload, null, 2));
    return 0;
  }
  const entries =
    target === 'all' ? Object.entries(configs) : [[target, configs[target]]];
  for (const [key, item] of entries) {
    console.log(`# ${item.label} (${key})`);
    console.log(`# ${item.note}`);
    console.log(item.config);
    if (entries.length > 1) console.log('');
  }
  return 0;
}

const [, , cmd, ...rest] = process.argv;

if (!cmd || cmd === '--help' || cmd === '-h' || cmd === 'help') {
  printHelp();
  process.exit(0);
}
if (cmd === '--version' || cmd === '-v') {
  console.log(pkg.version);
  process.exit(0);
}

let code = 2;
if (cmd === 'specs') code = cmdSpecs(rest);
else if (cmd === 'check') code = cmdCheck(rest);
else if (cmd === 'mcp-config') code = cmdMcpConfig(rest);
else {
  console.error(`Unknown command '${cmd}'. Run 'figlint --help' for usage.`);
}
process.exit(code);
