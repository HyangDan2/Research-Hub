/**
 * Derived view state. Every helper here preserves the "not measured" fact:
 * a radar series exists only when a group has a value on every axis AND the
 * metric declares a normalisation formula. Otherwise the chart stays empty.
 */
import type { ResearchBundle } from './loadData';
import type { BenchmarkDataset, BenchmarkGroup, ResearchDocument } from './schema';

export interface ScorecardRow {
  id: string;
  label: string;
  dimension: string;
  unit: string;
  candidates: string[];
  normalizationDefined: boolean;
  /** Aggregate across completed runs (all groups). `null` = not measured. */
  value: number | null;
  /** Per-group values from that group's own completed runs — never borrowed from another group. */
  values: Record<string, number | null>;
}

/**
 * A group's own value for a metric: the mean of its completed runs. A group with
 * no completed run measuring the metric is `null`, so an unmeasured comparison arm
 * can never display the treatment arm's number.
 */
export function groupMetricValue(benchmark: BenchmarkDataset, groupId: string, metricId: string): number | null {
  const values = benchmark.runs
    .filter((run) => run.groupId === groupId && run.status === 'completed')
    .map((run) => run.metrics[metricId])
    .filter((value): value is number => typeof value === 'number');
  if (values.length === 0) return null;
  return Number((values.reduce((sum, value) => sum + value, 0) / values.length).toFixed(1));
}

export function scorecardRows(research: ResearchDocument, benchmark: BenchmarkDataset): ScorecardRow[] {
  return research.metrics.map((metric) => ({
    id: metric.id,
    label: metric.label,
    dimension: metric.dimension,
    unit: metric.unit,
    candidates: metric.candidates,
    normalizationDefined: metric.normalization !== null,
    value: benchmark.metrics[metric.id] ?? null,
    values: Object.fromEntries(
      benchmark.groups.map((group) => [
        group.id,
        metric.normalization === null ? null : groupMetricValue(benchmark, group.id, metric.id),
      ]),
    ),
  }));
}

/** How many declared metrics this dataset actually measures (per group). */
export function measuredMetricCount(research: ResearchDocument, benchmark: BenchmarkDataset, groupId?: string): number {
  const rows = scorecardRows(research, benchmark);
  if (!groupId) return rows.filter((row) => typeof row.value === 'number').length;
  return rows.filter((row) => typeof row.values[groupId] === 'number').length;
}

export interface GroupMeasurementSummary {
  groupId: string;
  label: string;
  measured: number;
  total: number;
  completedRuns: number;
  plannedRuns: number;
}

export function groupMeasurementSummary(research: ResearchDocument, benchmark: BenchmarkDataset): GroupMeasurementSummary[] {
  return benchmark.groups.map((group) => ({
    groupId: group.id,
    label: group.label,
    measured: measuredMetricCount(research, benchmark, group.id),
    total: research.metrics.length,
    completedRuns: benchmark.runs.filter((run) => run.groupId === group.id && run.status === 'completed').length,
    plannedRuns: benchmark.runs.filter((run) => run.groupId === group.id && run.status === 'planned').length,
  }));
}

export function hasAnyMeasurement(benchmark: BenchmarkDataset): boolean {
  return (
    Object.values(benchmark.metrics).some((value) => typeof value === 'number') ||
    benchmark.runs.some((run) => Object.values(run.metrics).some((value) => typeof value === 'number'))
  );
}

export interface RadarSeries {
  groupId: string;
  label: string;
  values: number[];
}

/**
 * A radar polygon is only valid when every axis has a measured, normalised value
 * **for that group**. Using the dataset-wide aggregate for every arm would draw the
 * treatment arm's shape under an unmeasured baseline (BENCH-03 / 동일 조건 비교만 허용),
 * so each series reads its own group's completed runs and an arm with no numbers is
 * simply absent.
 */
export function radarSeries(research: ResearchDocument, benchmark: BenchmarkDataset): RadarSeries[] {
  if (research.metrics.length === 0) return [];
  if (research.metrics.some((metric) => metric.normalization === null)) return [];

  return benchmark.groups.flatMap((group) => {
    const values = research.metrics.map((metric) => groupMetricValue(benchmark, group.id, metric.id));
    if (values.some((value) => typeof value !== 'number')) return [];
    return [{ groupId: group.id, label: group.label, values: values as number[] }];
  });
}

export interface KpiSet {
  benchmarkRuns: number;
  completedRuns: number;
  publications: number;
  publishedPublications: number;
  evidenceArtifacts: number;
  verifiedArtifacts: number;
  plannedExperiments: number;
  intelligenceGain: number | null;
}

export function kpiSet(bundle: ResearchBundle): KpiSet {
  return {
    benchmarkRuns: bundle.benchmark.runs.length,
    completedRuns: bundle.benchmark.runs.filter((run) => run.status === 'completed').length,
    publications: bundle.publications.publications.length,
    publishedPublications: bundle.publications.publications.filter((item) => item.status === 'published').length,
    evidenceArtifacts: bundle.evidence.artifacts.length,
    verifiedArtifacts: bundle.evidence.artifacts.filter((item) => item.verification === 'verified').length,
    plannedExperiments: bundle.evidence.experiments.filter((item) => item.status === 'planned').length,
    /* BENCH-03: no overall intelligence gain is ever computed. */
    intelligenceGain: null,
  };
}

export interface RoadmapProgress {
  total: number;
  developmentComplete: number;
  researchVerified: number;
  currentStage: number;
}

export function roadmapProgress(research: ResearchDocument): RoadmapProgress {
  const developmentComplete = research.roadmap.filter((stage) => stage.development === 'complete').length;
  const researchVerified = research.roadmap.filter((stage) => stage.research === 'verified').length;
  const verifiedStages = research.roadmap.filter((stage) => stage.research === 'verified').map((stage) => stage.stage);
  const started = research.roadmap.filter((stage) => stage.development !== 'not-started' || stage.research !== 'not-started');
  const currentStage = verifiedStages.length > 0 ? Math.max(...verifiedStages) : started.length > 0 ? Math.max(...started.map((stage) => stage.stage)) : 1;
  return { total: research.roadmap.length, developmentComplete, researchVerified, currentStage };
}

export function groupById(benchmark: BenchmarkDataset, groupId: string): BenchmarkGroup | undefined {
  return benchmark.groups.find((group) => group.id === groupId);
}

export function unmeasuredConditionCount(research: ResearchDocument): number {
  return research.experimentalDesign.comparability.filter((field) => field.value === null).length;
}

export function nextRoadmapStage(research: ResearchDocument): ResearchDocument['roadmap'][number] | undefined {
  return research.roadmap.find((stage) => stage.research !== 'verified');
}
