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
  value: number | null;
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
 * A radar polygon is only valid when every axis has a measured, normalised
 * value. Partial coverage would draw a shape that implies data we do not have.
 */
export function radarSeries(research: ResearchDocument, benchmark: BenchmarkDataset): RadarSeries[] {
  if (research.metrics.length === 0) return [];
  if (research.metrics.some((metric) => metric.normalization === null)) return [];

  return benchmark.groups.flatMap((group) => {
    const values = research.metrics.map((metric) => benchmark.metrics[metric.id] ?? null);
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
