import { describe, expect, it } from 'vitest';
import {
  BenchmarkDatasetSchema,
  EvidenceIndexSchema,
  ManifestSchema,
  PublicationIndexSchema,
  ResearchSchema,
} from '../schemas/index.js';
import { clone, loadPublishedDataset } from './helpers/dataset';

describe('published dataset', () => {
  const dataset = loadPublishedDataset();

  it('manifest matches the contract', () => {
    const result = ManifestSchema.safeParse(dataset.manifest);
    expect(result.success).toBe(true);
  });

  it('research, benchmark, publication and evidence files match their contracts', () => {
    expect(ResearchSchema.safeParse(dataset.research).success).toBe(true);
    expect(BenchmarkDatasetSchema.safeParse(dataset.benchmark).success).toBe(true);
    expect(PublicationIndexSchema.safeParse(dataset.publications).success).toBe(true);
    expect(EvidenceIndexSchema.safeParse(dataset.evidence).success).toBe(true);
  });

  it('starts from an unmeasured benchmark with null metrics, never zero', () => {
    const benchmark = dataset.benchmark as { status: string; metrics: Record<string, number | null>; runs: unknown[] };
    expect(benchmark.status).toBe('pending');
    expect(benchmark.runs).toHaveLength(0);
    expect(Object.values(benchmark.metrics).every((value) => value === null)).toBe(true);
  });
});

describe('schema rejection', () => {
  const dataset = loadPublishedDataset();

  it('rejects a metric value outside 0–100', () => {
    const benchmark = clone(dataset.benchmark) as { metrics: Record<string, number | null> };
    benchmark.metrics.retrieval = 140;
    expect(BenchmarkDatasetSchema.safeParse(benchmark).success).toBe(false);
  });

  it('rejects an unknown field (strict contract)', () => {
    const benchmark = clone(dataset.benchmark) as Record<string, unknown>;
    benchmark.overallIntelligenceScore = 87;
    const result = BenchmarkDatasetSchema.safeParse(benchmark);
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues.some((issue) => issue.code === 'unrecognized_keys')).toBe(true);
    }
  });

  it('rejects a benchmark without three experimental groups', () => {
    const benchmark = clone(dataset.benchmark) as { groups: unknown[] };
    benchmark.groups = benchmark.groups.slice(0, 2);
    expect(BenchmarkDatasetSchema.safeParse(benchmark).success).toBe(false);
  });

  it('rejects a run that points at an unknown group', () => {
    const benchmark = clone(dataset.benchmark) as { runs: Array<Record<string, unknown>> };
    benchmark.runs.push({
      id: 'BR-001',
      groupId: 'ghost-group',
      status: 'planned',
      startedAt: null,
      completedAt: null,
      condition: {
        modelId: null,
        modelRevision: null,
        datasetId: null,
        datasetRevision: null,
        sampling: null,
        contextBudgetTokens: null,
        tokenBudget: null,
        toolAvailability: null,
        memoryAvailability: null,
        executionLimit: null,
        evaluatorVersion: null,
        trials: null,
        seed: null,
      },
      metrics: {},
      evidenceIds: [],
      notes: null,
    });
    expect(BenchmarkDatasetSchema.safeParse(benchmark).success).toBe(false);
  });

  it('rejects a research file with fewer than eight roadmap stages', () => {
    const research = clone(dataset.research) as { roadmap: unknown[] };
    research.roadmap = research.roadmap.slice(0, 5);
    expect(ResearchSchema.safeParse(research).success).toBe(false);
  });

  it('rejects an evidence artifact with a malformed hash', () => {
    const evidence = clone(dataset.evidence) as { artifacts: Array<Record<string, unknown>> };
    evidence.artifacts.push({
      id: 'EV-001',
      experimentId: 'E-001',
      label: 'Trace',
      path: 'evidence/trace.json',
      sha256: 'not-a-hash',
      sanitized: true,
      verification: 'verified',
      reviewedAt: '2026-12-04T00:00:00Z',
      reviewNote: null,
    });
    expect(EvidenceIndexSchema.safeParse(evidence).success).toBe(false);
  });
});
