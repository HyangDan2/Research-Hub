import { readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  DocsCatalogSchema,
  ProgressBoardSchema,
  validateBoard,
  validateDocsCatalog,
} from '../schemas/index.js';

const ROOT = path.resolve(__dirname, '..');
const DATA = path.join(ROOT, 'public', 'data');
const DOCS = path.join(DATA, 'docs');

function readBoard() {
  return JSON.parse(readFileSync(path.join(DATA, 'progress-board.json'), 'utf8'));
}

function readCatalog() {
  return JSON.parse(readFileSync(path.join(DOCS, 'catalog.json'), 'utf8'));
}

function readDocSources(): Record<string, string> {
  return Object.fromEntries(
    readdirSync(DOCS)
      .filter((file) => file.endsWith('.md'))
      .map((file) => [file, readFileSync(path.join(DOCS, file), 'utf8')]),
  );
}

describe('progress board data contract', () => {
  it('published progress-board.json passes the schema', () => {
    const parsed = ProgressBoardSchema.safeParse(readBoard());
    expect(parsed.success, parsed.success ? '' : JSON.stringify(parsed.error.issues)).toBe(true);
  });

  it('published docs catalog passes the schema', () => {
    const parsed = DocsCatalogSchema.safeParse(readCatalog());
    expect(parsed.success, parsed.success ? '' : JSON.stringify(parsed.error.issues)).toBe(true);
  });

  it('passes every cross-document rule', () => {
    const board = ProgressBoardSchema.parse(readBoard());
    const catalog = DocsCatalogSchema.parse(readCatalog());
    const sources = readDocSources();
    const issues = [...validateBoard(board, catalog), ...validateDocsCatalog(catalog, sources)];
    expect(issues.filter((issue) => issue.level === 'error')).toEqual([]);
  });

  it('rejects a board with a fabricated project / broken summary coverage', () => {
    const board = ProgressBoardSchema.parse(readBoard());
    const broken = {
      ...board,
      summary: board.summary.slice(0, 2),
    };
    const issues = validateBoard(broken, DocsCatalogSchema.parse(readCatalog()));
    expect(issues.some((issue) => issue.code === 'summary-coverage' && issue.level === 'error')).toBe(true);
  });

  it('rejects legacy jargon in public board copy', () => {
    const board = ProgressBoardSchema.parse(readBoard());
    const polluted = {
      ...board,
      projects: board.projects.map((project, index) =>
        index === 0 ? { ...project, stageLabel: 'R-001 benchmark Phase 2' } : project,
      ),
    };
    const issues = validateBoard(polluted, DocsCatalogSchema.parse(readCatalog()));
    expect(issues.filter((issue) => issue.code === 'public-copy').length).toBeGreaterThan(0);
  });

  it('rejects a catalog that points at a missing markdown file', () => {
    const catalog = DocsCatalogSchema.parse(readCatalog());
    const sources = readDocSources();
    delete sources['hdai.md'];
    const issues = validateDocsCatalog(catalog, sources);
    expect(issues.some((issue) => issue.code === 'missing-file')).toBe(true);
  });
});
