#!/usr/bin/env node
/**
 * Research Hub data contract validation (ARCH-03 / ARCH-04).
 *
 *   node scripts/validate-data.mjs
 *
 * Validates every published dataset against the Zod contracts in `schemas/`,
 * checks that referenced files actually exist, then applies the cross-document
 * research-integrity rules. Exits non-zero when any error is found, so CI stops
 * a deployment that would publish an unmeasured or untraceable number.
 */
import { access, readFile } from 'node:fs/promises';
import { constants } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  ArchitectureSchema,
  validateArchitecture,
  BenchmarkDatasetSchema,
  EvidenceIndexSchema,
  ManifestSchema,
  PublicationIndexSchema,
  ResearchSchema,
  validateDataset,
} from '../schemas/index.js';

const here = path.dirname(fileURLToPath(import.meta.url));

/* `--public=<dir>` lets scripts/qa-negative.mjs validate mutated copies of the
 * dataset with exactly this validator (QA-14). Default is the shipped folder. */
const publicArg = process.argv.find((value) => value.startsWith('--public='));
const PUBLIC_DIR = publicArg ? path.resolve(publicArg.slice('--public='.length)) : path.resolve(here, '..', 'public');
const DATA_DIR = path.join(PUBLIC_DIR, 'data');

let errorCount = 0;
let warningCount = 0;

function report(level, scope, message) {
  const mark = level === 'error' ? '✕' : level === 'warning' ? '!' : '✓';
  const stream = level === 'error' ? console.error : console.log;
  stream(`  ${mark} [${scope}] ${message}`);
  if (level === 'error') errorCount += 1;
  if (level === 'warning') warningCount += 1;
}

async function readJson(relativePath) {
  const absolute = path.resolve(DATA_DIR, relativePath);
  if (!absolute.startsWith(DATA_DIR + path.sep)) {
    throw new Error(`path escapes public/data: ${relativePath}`);
  }
  const text = await readFile(absolute, 'utf8');
  return JSON.parse(text);
}

async function assertFile(relativeToPublic, label) {
  const absolute = path.resolve(PUBLIC_DIR, relativeToPublic);
  if (!absolute.startsWith(PUBLIC_DIR + path.sep)) {
    report('error', 'path', `${label}: "${relativeToPublic}" escapes public/`);
    return false;
  }
  try {
    await access(absolute, constants.R_OK);
    return true;
  } catch {
    report('error', 'path', `${label}: file not found — public/${relativeToPublic}`);
    return false;
  }
}

function parseWith(schema, data, scope) {
  const result = schema.safeParse(data);
  if (result.success) {
    report('info', scope, 'schema valid');
    return result.data;
  }
  for (const issue of result.error.issues) {
    const where = issue.path.length ? issue.path.join('.') : '(root)';
    report('error', scope, `${where}: ${issue.message}`);
  }
  return null;
}

/** Research-level paths are relative to the research directory. */
function resolveResearchFile(manifestPath, relativePath) {
  const researchDir = path.posix.dirname(manifestPath);
  return path.posix.normalize(path.posix.join(researchDir, relativePath));
}

async function main() {
  console.log('HD2Lab Research Hub — data contract validation');
  console.log(`data directory: ${path.relative(path.resolve(here, '..'), DATA_DIR) || DATA_DIR}`);

  let manifestRaw;
  try {
    manifestRaw = await readJson('manifest.json');
  } catch (error) {
    report('error', 'manifest.json', error instanceof Error ? error.message : String(error));
    finish();
    return;
  }

  const manifest = parseWith(ManifestSchema, manifestRaw, 'manifest.json');
  if (!manifest) {
    finish();
    return;
  }

  const plannedIds = new Set(manifest.planned.map((entry) => entry.id));
  for (const entry of manifest.researches) {
    if (plannedIds.has(entry.id)) {
      report('error', 'manifest.json', `"${entry.id}" is listed both as an active and a planned research`);
    }
  }

  for (const entry of manifest.researches) {
    console.log(`\n${entry.id} — ${entry.title}`);
    for (const [label, file] of [
      ['research', entry.path],
      ['benchmarks', entry.benchmarkPath],
      ['publications', entry.publicationsPath],
      ['evidence', entry.evidencePath],
    ]) {
      await assertFile(path.posix.join('data', file), `${entry.id} ${label}`);
    }

    const research = parseWith(ResearchSchema, await readJson(entry.path), `${entry.id} research.json`);
    const benchmark = parseWith(BenchmarkDatasetSchema, await readJson(entry.benchmarkPath), `${entry.id} benchmark.json`);
    const publications = parseWith(PublicationIndexSchema, await readJson(entry.publicationsPath), `${entry.id} publications.json`);
    const evidence = parseWith(EvidenceIndexSchema, await readJson(entry.evidencePath), `${entry.id} evidence.json`);
    if (!research || !benchmark || !publications || !evidence) continue;

    const researchDir = path.posix.dirname(entry.path);
    for (const [label, declared, expected] of [
      ['benchmarkPath', research.benchmarkPath, entry.benchmarkPath],
      ['publicationsPath', research.publicationsPath, entry.publicationsPath],
      ['evidencePath', research.evidencePath, entry.evidencePath],
    ]) {
      if (resolveResearchFile(entry.path, declared) !== expected) {
        report('error', `${entry.id} research.json`, `${label} "${declared}" does not resolve to the manifest entry "${expected}"`);
      }
    }

    for (const [label, file] of [
      ['hypothesis.md', research.hypothesis.markdown],
      ['methodology.md', research.methodology.markdown],
    ]) {
      await assertFile(path.posix.join('data', researchDir, file), `${entry.id} ${label}`);
    }

    for (const publication of publications.publications) {
      await assertFile(path.posix.join('data', researchDir, 'publications', publication.file), `${publication.id} document`);
      for (const item of publication.supplementary) {
        await assertFile(path.posix.join('data', researchDir, 'publications', item.path), `${publication.id} supplementary "${item.label}"`);
      }
    }
    for (const artifact of evidence.artifacts) {
      await assertFile(path.posix.join('data', researchDir, 'evidence', artifact.path), `${artifact.id} artifact`);
    }

    if (entry.architecturePath) {
      const architecture = parseWith(ArchitectureSchema, await readJson(entry.architecturePath), `${entry.id} architecture`);
      if (architecture) {
        for (const issue of validateArchitecture(architecture)) report('error', 'architecture', issue);
        for (const diagram of architecture.diagrams) {
          for (const asset of [diagram.source, diagram.svg]) {
            await assertFile(path.posix.join('data', researchDir, asset), diagram.id);
          }
        }
        for (const item of architecture.evidence) {
          if (item.url) await assertFile(path.posix.join('data', researchDir, item.url), item.id);
        }
      }
    }

    const result = validateDataset({ manifest, research, benchmark, publications, evidence });
    for (const item of result.issues) {
      report(item.level, 'integrity', `${item.code} @ ${item.path} — ${item.message}`);
    }
    if (result.ok && result.issues.length === 0) {
      report('info', 'integrity', 'all cross-document rules pass');
    }
  }

  finish();
}

function finish() {
  console.log(`\n${errorCount === 0 ? 'PASS' : 'FAIL'} — ${errorCount} error(s), ${warningCount} warning(s)`);
  if (errorCount > 0) process.exitCode = 1;
}

await main();
