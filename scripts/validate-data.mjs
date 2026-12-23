#!/usr/bin/env node
/**
 * Research Hub data validation.
 *
 *   node scripts/validate-data.mjs
 *
 * Validates the progress board and the document catalog against the Zod
 * contracts in `schemas/`, checks that every referenced Markdown file exists,
 * and applies the cross-document rules. Exits non-zero on any error so CI
 * stops a deployment that would publish a broken or unsafe board.
 */
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  DocsCatalogSchema,
  ProgressBoardSchema,
  validateBoard,
  validateDocsCatalog,
} from '../schemas/index.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.resolve(here, '..', 'public');
const DATA_DIR = path.join(PUBLIC_DIR, 'data');
const DOCS_DIR = path.join(DATA_DIR, 'docs');

let errorCount = 0;
let warningCount = 0;

function report(level, scope, message) {
  const mark = level === 'error' ? '✕' : level === 'warning' ? '!' : '✓';
  const stream = level === 'error' ? console.error : console.log;
  stream(`  ${mark} [${scope}] ${message}`);
  if (level === 'error') errorCount += 1;
  if (level === 'warning') warningCount += 1;
}

async function readJson(file, scope) {
  try {
    return JSON.parse(await readFile(file, 'utf8'));
  } catch (error) {
    report('error', scope, error instanceof Error ? error.message : String(error));
    return null;
  }
}

function parseWith(schema, data, scope) {
  const result = schema.safeParse(data);
  if (result.success) return result.data;
  for (const issue of result.error.issues) {
    const where = issue.path.length ? issue.path.join('.') : '(root)';
    report('error', scope, `${where}: ${issue.message}`);
  }
  return null;
}

async function main() {
  console.log('HD2Lab Research Hub — data validation');
  console.log(`data directory: ${path.relative(path.resolve(here, '..'), DATA_DIR)}`);

  console.log('\nprogress-board.json');
  const boardRaw = await readJson(path.join(DATA_DIR, 'progress-board.json'), 'progress-board.json');
  const catalogRaw = await readJson(path.join(DOCS_DIR, 'catalog.json'), 'docs/catalog.json');

  const board = boardRaw ? parseWith(ProgressBoardSchema, boardRaw, 'progress-board.json') : null;
  if (board) report('info', 'progress-board.json', 'schema valid');

  const catalog = catalogRaw ? parseWith(DocsCatalogSchema, catalogRaw, 'docs/catalog.json') : null;
  if (catalog) report('info', 'docs/catalog.json', 'schema valid');

  let sources = {};
  if (catalog) {
    console.log('\ndocs/');
    const entries = await readdir(DOCS_DIR, { withFileTypes: true });
    const files = entries.filter((entry) => entry.isFile() && entry.name.endsWith('.md')).map((entry) => entry.name);
    sources = Object.fromEntries(await Promise.all(files.map(async (file) => [file, await readFile(path.join(DOCS_DIR, file), 'utf8')])));
    report('info', 'docs', `markdown files: ${files.length}`);

    for (const doc of catalog.docs) {
      if (!sources[doc.file]) continue;
      report('info', `docs/${doc.file}`, `${doc.title}`);
    }
  }

  if (board && catalog) {
    console.log('\nintegrity');
    const issues = [...validateBoard(board, catalog), ...validateDocsCatalog(catalog, sources)];
    for (const issue of issues) report(issue.level, issue.code, `${issue.path} — ${issue.message}`);
    if (issues.every((issue) => issue.level !== 'error')) report('info', 'integrity', 'all cross-document rules pass');
  }

  console.log(`\n${errorCount === 0 ? 'PASS' : 'FAIL'} — ${errorCount} error(s), ${warningCount} warning(s)`);
  if (errorCount > 0) process.exitCode = 1;
}

await main();
