import {
  BenchmarkDatasetSchema,
  EvidenceIndexSchema,
  ManifestSchema,
  PublicationIndexSchema,
  ResearchSchema,
} from './schema';
import type {
  BenchmarkDataset,
  EvidenceIndex,
  Manifest,
  PublicationIndex,
  ResearchDocument,
  ResearchEntry,
} from './schema';
import { validateArchitecture, validateDataset } from '../../schemas/integrity.js';
import { ArchitectureSchema, type Architecture } from '../../schemas/architecture.js';

export class DataContractError extends Error {
  readonly file: string;
  readonly issues: string[];

  constructor(file: string, issues: string[]) {
    super(`${file}: ${issues.length} contract issue(s)`);
    this.name = 'DataContractError';
    this.file = file;
    this.issues = issues;
  }
}

export interface ResearchBundle {
  entry: ResearchEntry;
  research: ResearchDocument;
  benchmark: BenchmarkDataset;
  publications: PublicationIndex;
  evidence: EvidenceIndex;
  architecture?: Architecture;
  /** Directory of the research inside `public/data/` (for markdown and artifacts). */
  dir: string;
}

export interface Dataset {
  baseUrl: string;
  manifest: Manifest;
  bundles: ResearchBundle[];
  bundleById: Map<string, ResearchBundle>;
}

export function dataUrl(baseUrl: string, relativePath: string): string {
  return `${baseUrl}data/${relativePath}`;
}

export function publicUrl(baseUrl: string, relativeToPublic: string): string {
  return `${baseUrl}${relativeToPublic}`;
}

/** Path of a research-scoped file (markdown / artifact) relative to `public/data/`. */
export function researchFilePath(bundle: ResearchBundle, relativePath: string): string {
  return `${bundle.dir}/${relativePath}`.replace(/\/\.\//g, '/');
}

function issueLines(error: { issues: Array<{ path: Array<string | number>; message: string }> }): string[] {
  return error.issues.map((issue) => {
    const where = issue.path.length > 0 ? issue.path.join('.') : '(root)';
    return `${where}: ${issue.message}`;
  });
}

async function fetchJson(url: string, label: string): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(url);
  } catch {
    throw new DataContractError(label, [`네트워크에서 파일을 가져오지 못했습니다 — ${url}`]);
  }
  if (!response.ok) {
    throw new DataContractError(label, [`HTTP ${response.status} — ${url}`]);
  }
  try {
    return await response.json();
  } catch {
    throw new DataContractError(label, ['JSON을 해석할 수 없습니다.']);
  }
}

async function loadWithSchema<T>(
  schema: { safeParse: (value: unknown) => { success: true; data: T } | { success: false; error: { issues: Array<{ path: Array<string | number>; message: string }> } } },
  url: string,
  label: string,
): Promise<T> {
  const raw = await fetchJson(url, label);
  const result = schema.safeParse(raw);
  if (!result.success) {
    throw new DataContractError(label, issueLines(result.error));
  }
  return result.data;
}

export async function loadDataset(baseUrl: string): Promise<Dataset> {
  const manifest = await loadWithSchema<Manifest>(ManifestSchema, dataUrl(baseUrl, 'manifest.json'), 'data/manifest.json');

  const bundles = await Promise.all(
    manifest.researches.map(async (entry): Promise<ResearchBundle> => {
      const [research, benchmark, publications, evidence] = await Promise.all([
        loadWithSchema<ResearchDocument>(ResearchSchema, dataUrl(baseUrl, entry.path), `data/${entry.path}`),
        loadWithSchema<BenchmarkDataset>(BenchmarkDatasetSchema, dataUrl(baseUrl, entry.benchmarkPath), `data/${entry.benchmarkPath}`),
        loadWithSchema<PublicationIndex>(PublicationIndexSchema, dataUrl(baseUrl, entry.publicationsPath), `data/${entry.publicationsPath}`),
        loadWithSchema<EvidenceIndex>(EvidenceIndexSchema, dataUrl(baseUrl, entry.evidencePath), `data/${entry.evidencePath}`),
      ]);

      const dir = entry.path.replace(/\/[^/]+$/, '');
      const integrity = validateDataset({ manifest, research, benchmark, publications, evidence });
      if (!integrity.ok) {
        throw new DataContractError(
          `data/${entry.slug}`,
          integrity.issues.filter((item) => item.level === 'error').map((item) => `${item.code} @ ${item.path} — ${item.message}`),
        );
      }
      if (research.id !== entry.id) {
        throw new DataContractError(`data/${entry.path}`, [`research.id "${research.id}" does not match manifest id "${entry.id}"`]);
      }

      const architecture = entry.architecturePath
        ? await loadWithSchema<Architecture>(ArchitectureSchema, dataUrl(baseUrl, entry.architecturePath), entry.architecturePath)
        : undefined;
      if (architecture) {
        const issues = validateArchitecture(architecture);
        if (issues.length) throw new DataContractError(entry.architecturePath ?? entry.path, issues);
      }
      return { entry, research, benchmark, publications, evidence, dir, architecture };
    }),
  );

  const bundleById = new Map(bundles.map((bundle) => [bundle.research.id, bundle]));
  return { baseUrl, manifest, bundles, bundleById };
}

export async function loadText(baseUrl: string, relativePath: string): Promise<string> {
  const response = await fetch(dataUrl(baseUrl, relativePath));
  if (!response.ok) {
    throw new Error(`HTTP ${response.status} — ${relativePath}`);
  }
  return response.text();
}
