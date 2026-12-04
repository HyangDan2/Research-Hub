import { describe, expect, it } from 'vitest';
import { validateDataset } from '../schemas/integrity.js';
import { formatMeasurement } from '../src/domain/format';
import { kpiSet, radarSeries, roadmapProgress } from '../src/domain/scorecard';
import { clone, loadPublishedDataset } from './helpers/dataset';

type AnyDataset = {
  manifest: any;
  research: any;
  benchmark: any;
  publications: any;
  evidence: any;
};

function dataset(): AnyDataset {
  return clone(loadPublishedDataset()) as AnyDataset;
}

function codes(result: { issues: Array<{ level: string; code: string }> }): string[] {
  return result.issues.filter((entry) => entry.level === 'error').map((entry) => entry.code);
}

describe('research integrity rules', () => {
  it('accepts the published dataset', () => {
    const result = validateDataset(dataset());
    expect(result.issues.filter((entry) => entry.level === 'error')).toEqual([]);
    expect(result.ok).toBe(true);
  });

  it('never shows a score without a normalisation formula', () => {
    const data = dataset();
    data.benchmark.metrics.retrieval = 71;
    data.benchmark.status = 'partial';
    const result = validateDataset(data);
    expect(codes(result)).toContain('score-without-normalization');
    expect(codes(result)).toContain('score-without-run');
  });

  it('rejects a completed run without evidence', () => {
    const data = dataset();
    data.benchmark.runs.push({
      id: 'BR-001',
      groupId: 'agcore-full',
      status: 'completed',
      startedAt: '2026-12-04T00:00:00Z',
      completedAt: '2026-12-04T01:00:00Z',
      condition: {
        modelId: 'model',
        modelRevision: '1',
        datasetId: 'suite',
        datasetRevision: '1',
        sampling: 'temperature=0',
        contextBudgetTokens: 32000,
        tokenBudget: 64000,
        toolAvailability: 'same',
        memoryAvailability: 'same',
        executionLimit: '10m',
        evaluatorVersion: '1',
        trials: 3,
        seed: 7,
      },
      metrics: {},
      evidenceIds: [],
      notes: null,
    });
    data.benchmark.status = 'partial';
    const result = validateDataset(data);
    expect(codes(result)).toContain('completed-run-without-evidence');
    expect(codes(result)).toContain('completed-run-without-metrics');
  });

  it('a verified artifact must be sanitized and reviewed', () => {
    const data = dataset();
    data.evidence.artifacts.push({
      id: 'EV-001',
      experimentId: 'E-001',
      label: 'Raw trace',
      path: 'evidence/trace.json',
      sha256: 'a'.repeat(64),
      sanitized: false,
      verification: 'verified',
      reviewedAt: null,
      reviewNote: null,
    });
    const result = validateDataset(data);
    expect(codes(result)).toContain('verified-unsanitized');
    expect(codes(result)).toContain('verified-without-review');
  });

  it('measured results require a verified artifact', () => {
    const data = dataset();
    data.evidence.experiments[0].result = { status: 'measured', metrics: { retrieval: 40 } };
    const result = validateDataset(data);
    expect(codes(result)).toContain('measured-without-verified-evidence');
  });

  it('rejects a publication that links an unknown run', () => {
    const data = dataset();
    data.publications.publications[0].benchmarkRunIds = ['BR-999'];
    const result = validateDataset(data);
    expect(codes(result)).toContain('missing-benchmark-run');
  });

  it('rejects any aggregate intelligence score field (BENCH-03)', () => {
    const data = dataset();
    data.benchmark.results = { intelligenceScore: 91 };
    const result = validateDataset(data);
    expect(codes(result)).toContain('forbidden-aggregate-score');
  });

  it('rejects files that belong to another research', () => {
    const data = dataset();
    data.benchmark.researchId = 'R-009';
    const result = validateDataset(data);
    expect(codes(result)).toContain('research-id-mismatch');
  });
});

describe('view state keeps missing data missing', () => {
  const data = dataset();

  it('formats null as N/A, never 0', () => {
    expect(formatMeasurement(null)).toBe('N/A');
    expect(formatMeasurement(undefined)).toBe('N/A');
    expect(formatMeasurement(0)).toBe('0');
    expect(formatMeasurement(72.456)).toBe('72.46');
  });

  it('produces no radar series while metrics are null', () => {
    expect(radarSeries(data.research, data.benchmark)).toEqual([]);
  });

  it('produces a radar series only when every axis and normalisation exists', () => {
    const research = clone(data.research);
    research.metrics = research.metrics.map((metric: any) => ({
      ...metric,
      normalization: { scale: [0, 100], formula: 'normalised' },
    }));
    const benchmark = clone(data.benchmark);
    benchmark.metrics = { retrieval: 60, memory: 55, reasoning: 70, toolUsage: 65, verification: 58, efficiency: 40 };

    const series = radarSeries(research, benchmark);
    expect(series).toHaveLength(3);
    expect(series[2].values).toHaveLength(6);

    benchmark.metrics.efficiency = null;
    expect(radarSeries(research, benchmark)).toEqual([]);
  });

  it('never derives an intelligence gain', () => {
    const bundle = {
      entry: data.manifest.researches[0],
      research: data.research,
      benchmark: data.benchmark,
      publications: data.publications,
      evidence: data.evidence,
      dir: 'research/R-001-HDAI',
    };
    expect(kpiSet(bundle).intelligenceGain).toBeNull();
  });

  it('separates development completion from research verification', () => {
    const progress = roadmapProgress(data.research);
    expect(progress.total).toBe(8);
    expect(progress.developmentComplete).toBe(1);
    expect(progress.researchVerified).toBe(0);
  });
});
