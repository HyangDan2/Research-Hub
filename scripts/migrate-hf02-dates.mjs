#!/usr/bin/env node
/**
 * WO-RH-HF02 WP-06 — Last Updated data contract migration.
 *
 *   node scripts/migrate-hf02-dates.mjs [--check]
 *
 * Adds the lifecycle fields the latest-first list depends on, using only facts
 * already in the repository:
 *
 *   research        createdAt = startedAt (the day the research began)
 *                   revision  = documented revision (1.0 until the document changes)
 *   publications    publishedAt = the editorial `date`
 *                   updatedAt   = the last commit that changed that document file
 *                                 (a rebuild or redeploy never touches it)
 *
 * Nothing else is invented: benchmark/evidence files keep their existing
 * updatedAt, IDs and cross references. Running twice is a no-op.
 */
import { execFileSync } from 'node:child_process';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const CHECK = process.argv.includes('--check');
const DATA = path.resolve('public/data');
const SCHEMA_VERSION = '1.1';

function gitTime(args) {
  try {
    return execFileSync('git', args, { encoding: 'utf8' }).trim() || null;
  } catch {
    return null;
  }
}

function fileFirstCommit(file) {
  return gitTime(['log', '--reverse', '--format=%cI', '--', file]).split('\n').filter(Boolean)[0] ?? null;
}

function fileLastCommit(file) {
  const lines = gitTime(['log', '--format=%cI', '--', file]).split('\n').filter(Boolean);
  return lines[0] ?? null;
}

/** Rebuilds the object with `insert` placed right after `after`, keeping every other key in place. */
function withFields(record, insert, after) {
  const out = {};
  for (const [key, value] of Object.entries(record)) {
    out[key] = value;
    if (key === after) Object.assign(out, insert);
  }
  for (const [key, value] of Object.entries(insert)) {
    if (!(key in out)) out[key] = value;
  }
  return out;
}

function writeJson(file, value) {
  const next = `${JSON.stringify(value, null, 2)}\n`;
  const current = readFileSync(file, 'utf8');
  if (current === next) return false;
  if (!CHECK) writeFileSync(file, next);
  return true;
}

const changes = [];
const researchDirs = readdirSync(path.join(DATA, 'research'), { withFileTypes: true })
  .filter((entry) => entry.isDirectory())
  .map((entry) => entry.name);

for (const dir of researchDirs) {
  const root = path.join(DATA, 'research', dir);
  const researchFile = path.join(root, 'research.json');
  const research = JSON.parse(readFileSync(researchFile, 'utf8'));

  const researchNext = withFields(
    { ...research, schemaVersion: SCHEMA_VERSION },
    {
      createdAt: research.createdAt ?? research.startedAt,
      revision: research.revision ?? '1.0',
    },
    'updatedAt',
  );
  if (writeJson(researchFile, researchNext)) changes.push(`research/${dir}/research.json`);

  for (const [name, key] of [
    ['benchmarks/benchmark.json', 'benchmark'],
    ['evidence/evidence.json', 'evidence'],
  ]) {
    const file = path.join(root, name);
    const data = JSON.parse(readFileSync(file, 'utf8'));
    if (data.schemaVersion !== SCHEMA_VERSION && writeJson(file, { ...data, schemaVersion: SCHEMA_VERSION })) {
      changes.push(`research/${dir}/${name} (schemaVersion, ${key})`);
    }
  }

  const publicationsFile = path.join(root, 'publications/publications.json');
  const publications = JSON.parse(readFileSync(publicationsFile, 'utf8'));
  const nextPublications = {
    ...publications,
    schemaVersion: SCHEMA_VERSION,
    publications: publications.publications.map((entry) => {
      const documentPath = path.join(root, 'publications', entry.file);
      const lastChange = fileLastCommit(documentPath) ?? `${entry.date}T00:00:00Z`;
      const firstCommit = fileFirstCommit(documentPath);
      const updatedAt = lastChange;
      return withFields(
        { ...entry },
        {
          publishedAt: entry.publishedAt ?? entry.date,
          createdAt: entry.createdAt ?? firstCommit ?? entry.date,
          updatedAt: entry.updatedAt ?? updatedAt,
        },
        'date',
      );
    }),
  };
  if (writeJson(publicationsFile, nextPublications)) changes.push(`research/${dir}/publications/publications.json`);
}

const manifestFile = path.join(DATA, 'manifest.json');
const manifest = JSON.parse(readFileSync(manifestFile, 'utf8'));
if (manifest.schemaVersion !== SCHEMA_VERSION && writeJson(manifestFile, { ...manifest, schemaVersion: SCHEMA_VERSION })) {
  changes.push('manifest.json (schemaVersion)');
}

console.log(changes.length === 0 ? 'data contract already migrated' : `${CHECK ? 'would change' : 'changed'}:\n- ${changes.join('\n- ')}`);
