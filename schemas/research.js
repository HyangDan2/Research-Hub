import { z } from 'zod';
import {
  DevelopmentStatus,
  DimensionId,
  Id,
  IsoDate,
  IsoTimestamp,
  MetricId,
  NonEmpty,
  Normalization,
  NullableNumber,
  PublicPath,
  ResearchPhaseStatus,
  ResearchStatus,
  SchemaVersion,
} from './common.js';

export const MetricDefinitionSchema = z.object({
  id: MetricId,
  label: NonEmpty,
  dimension: DimensionId,
  unit: NonEmpty,
  direction: z.enum(['higher-is-better', 'lower-is-better']),
  candidates: z.array(NonEmpty).min(1),
  normalization: Normalization,
});

export const ArchitectureComponentSchema = z.object({
  id: NonEmpty,
  name: NonEmpty,
  responsibility: NonEmpty,
  status: z.enum(['defined', 'in-progress', 'planned']),
});

export const ComparisonGroupSchema = z.object({
  id: NonEmpty,
  label: NonEmpty,
  description: NonEmpty,
});

export const ComparabilityFieldSchema = z.object({
  key: NonEmpty,
  /** `null` until the value is fixed for an actual run. */
  value: z.string().nullable(),
  note: NonEmpty.optional(),
});

export const MethodologyStepSchema = z.object({
  id: NonEmpty,
  title: NonEmpty,
  detail: NonEmpty,
});

export const RoadmapStageSchema = z.object({
  stage: z.number().int().min(1).max(8),
  id: NonEmpty,
  title: NonEmpty,
  development: DevelopmentStatus,
  research: ResearchStatus,
  note: NonEmpty.optional(),
});

export const ResearchSchema = z.object({
  schemaVersion: SchemaVersion,
  id: Id,
  slug: NonEmpty,
  title: NonEmpty,
  shortTitle: NonEmpty,
  subtitle: NonEmpty,
  question: NonEmpty,
  status: ResearchPhaseStatus,
  phase: NonEmpty,
  startedAt: IsoDate,
  /** Document creation and last real change (WP-06). Dates stay date-only when that is all that is known. */
  createdAt: IsoTimestamp,
  updatedAt: IsoTimestamp,
  /** Published document revision; bumped only when the document changes. */
  revision: NonEmpty,
  lead: NonEmpty,
  summary: NonEmpty,
  hypothesis: z.object({
    statement: NonEmpty,
    markdown: PublicPath,
  }),
  methodology: z.object({
    markdown: PublicPath,
    steps: z.array(MethodologyStepSchema).min(1),
  }),
  architecture: z.array(ArchitectureComponentSchema).min(1),
  experimentalDesign: z.object({
    independentVariable: NonEmpty,
    comparisonGroups: z.array(ComparisonGroupSchema).min(2),
    comparability: z.array(ComparabilityFieldSchema).min(1),
    trialsPerCondition: NullableNumber,
    seedPolicy: NonEmpty,
    evaluator: NonEmpty,
  }),
  metrics: z.array(MetricDefinitionSchema).min(1),
  limitations: z.array(NonEmpty).min(1),
  roadmap: z.array(RoadmapStageSchema).length(8),
  benchmarkPath: PublicPath,
  publicationsPath: PublicPath,
  evidencePath: PublicPath,
});

/** @typedef {import('zod').infer<typeof ResearchSchema>} Research */
