#!/usr/bin/env node
/**
 * Browser qualification entry point — `npm run qa:browser` and the Pages
 * workflow (`.github/workflows/deploy.yml` step 6) call this file.
 *
 * It keeps the historical command line (`--shots`, `--json`, `--md`) and
 * delegates to the two runners that replaced the Phase-4 script:
 *
 *   scripts/qa-wo-ui-final.mjs  — shell measurements + screenshots
 *   scripts/qa-wo-final-qa.mjs  — QA-01 … QA-22 acceptance matrix
 *
 * (WO-RH-UI-FINAL-CORRECTION replaced the shell, so assertions written against
 * `.detail-head`, `.section-nav` and the floating share button no longer apply;
 * the work order's own QA matrix is the gate now.)
 *
 *   node scripts/qa-browser.mjs [--shots=<dir>] [--json=<file>] [--md=<file>]
 */
import { spawnSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};

const OUT = path.resolve(arg('shots', '.qa/wo-final'));
const JSON_OUT = path.resolve(arg('json', path.join(OUT, 'results.json')));
const MD_OUT = path.resolve(arg('md', path.join(OUT, 'summary.md')));
mkdirSync(OUT, { recursive: true });

const run = (script, args) => {
  const outcome = spawnSync(process.execPath, [path.join('scripts', script), ...args], { stdio: 'inherit' });
  return outcome.status ?? 1;
};

let status = 0;

/* 1. shell measurements, screenshots, drawer contract, history */
status = run('qa-wo-ui-final.mjs', [`--out=${OUT}`, '--label=after']) || status;

/* 2. acceptance matrix in bounded groups (the file merges by check id) */
for (const group of [
  'QA-01,QA-02,QA-03,QA-04,QA-05,QA-06',
  'QA-07,QA-08,QA-09,QA-10',
  'QA-11,QA-12,QA-13,QA-14,QA-15,QA-16,QA-17,QA-18,QA-19,QA-21,QA-22',
]) {
  status = run('qa-wo-final-qa.mjs', [`--out=${OUT}`, '--name=matrix', `--only=${group}`]) || status;
}

/* 3. keep the historical artifact paths (workflow inputs) populated */
const matrixFile = path.join(OUT, 'matrix.json');
if (existsSync(matrixFile)) {
  mkdirSync(path.dirname(JSON_OUT), { recursive: true });
  copyFileSync(matrixFile, JSON_OUT);
  const matrix = JSON.parse(readFileSync(matrixFile, 'utf8'));
  const rows = matrix.results
    .map((item) => `| ${item.id} | ${item.title} | **${item.status}** | ${String(item.detail).replace(/\|/g, '\\|')} |`)
    .join('\n');
  mkdirSync(path.dirname(MD_OUT), { recursive: true });
  writeFileSync(
    MD_OUT,
    [
      '# Research Hub — Browser QA summary',
      '',
      `- generated: ${matrix.generatedAt}`,
      `- chromium: ${matrix.chromium}`,
      `- totals: PASS ${matrix.totals.pass} · FAIL ${matrix.totals.fail} · UNVERIFIED ${matrix.totals.unverified}`,
      '',
      '| ID | 항목 | 결과 | 근거 |',
      '| --- | --- | --- | --- |',
      rows,
      '',
      '상세 보고: `docs/qa/wo-final/report.md`',
      '',
    ].join('\n'),
  );
}

console.log(status === 0 ? '\nBrowser QA: PASS' : '\nBrowser QA: FAIL');
process.exit(status);
