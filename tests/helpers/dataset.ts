import { readFileSync } from 'node:fs';
import path from 'node:path';

/** Reads the published dataset from disk for tests (never used by the app). */
export function readJson<T = unknown>(relativePath: string): T {
  return JSON.parse(readFileSync(path.resolve(process.cwd(), 'public/data', relativePath), 'utf8')) as T;
}

export function readText(relativePath: string): string {
  return readFileSync(path.resolve(process.cwd(), relativePath), 'utf8');
}

export function loadPublishedDataset() {
  const manifest = readJson('manifest.json');
  const entry = (manifest as { researches: Array<Record<string, string>> }).researches[0];
  return {
    manifest,
    research: readJson(entry.path),
    benchmark: readJson(entry.benchmarkPath),
    publications: readJson(entry.publicationsPath),
    evidence: readJson(entry.evidencePath),
  };
}

export function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}
