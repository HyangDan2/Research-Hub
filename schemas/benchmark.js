import { z } from 'zod';
import {
  BenchmarkStatus,
  Id,
  IsoDateTime,
  LineStyle,
  MarkerShape,
  Measurement,
  MetricId,
  NonEmpty,
  NullableNumber,
  NullableString,
  RunStatus,
  SchemaVersion,
} from './common.js';

/**
 * Every field of a run condition is recorded so two runs can be compared.
 * `null` = not yet fixed. Absence of a value must never be read as "same".
 */
export const RunConditionSchema = z
  .object({
    modelId: NullableString,
    modelRevision: NullableString,
    datasetId: NullableString,
    datasetRevision: NullableString,
    sampling: NullableString,
    contextBudgetTokens: NullableNumber,
    tokenBudget: NullableNumber,
    toolAvailability: NullableString,
    memoryAvailability: NullableString,
    executionLimit: NullableString,
    evaluatorVersion: NullableString,
    trials: NullableNumber,
    seed: NullableNumber,
  })
  .strict();

export const BenchmarkRunSchema = z
  .object({
    id: Id,
    groupId: NonEmpty,
    status: RunStatus,
    startedAt: NullableString,
    completedAt: NullableString,
    condition: RunConditionSchema,
    /** Normalised metric values for this run; empty until measured. */
    metrics: z.record(MetricId, Measurement),
    evidenceIds: z.array(Id),
    notes: NullableString,
  })
  .strict();

export const BenchmarkGroupSchema = z
  .object({
    id: NonEmpty,
    label: NonEmpty,
    role: z.enum(['baseline', 'control', 'treatment']),
    description: NonEmpty,
    lineStyle: LineStyle,
    marker: MarkerShape,
  })
  .strict();

export const AblationEntrySchema = z
  .object({
    component: NonEmpty,
    contribution: NullableNumber,
    note: NullableString,
  })
  .strict();

export const QualityCostPointSchema = z
  .object({
    runId: Id,
    groupId: NonEmpty,
    quality: Measurement,
    costUsd: NullableNumber,
  })
  .strict();

export const TokenPointSchema = z
  .object({
    runId: Id,
    groupId: NonEmpty,
    tokens: NullableNumber,
  })
  .strict();

export const LatencyPointSchema = z
  .object({
    runId: Id,
    groupId: NonEmpty,
    p50Ms: NullableNumber,
    p95Ms: NullableNumber,
  })
  .strict();

export const ParetoPointSchema = z
  .object({
    runId: Id,
    groupId: NonEmpty,
    quality: Measurement,
    costUsd: NullableNumber,
    onFrontier: z.boolean(),
  })
  .strict();

export const BenchmarkDatasetSchema = z
  .object({
    schemaVersion: SchemaVersion,
    researchId: Id,
    status: BenchmarkStatus,
    updatedAt: IsoDateTime,
    /** Aggregate score per metric id across completed runs. `null` = not measured. */
    metrics: z.record(MetricId, Measurement),
    trials: NullableNumber,
    groups: z.array(BenchmarkGroupSchema).length(3),
    runs: z.array(BenchmarkRunSchema),
    ablation: z.array(AblationEntrySchema),
    qualityCost: z.array(QualityCostPointSchema),
    tokenConsumption: z.array(TokenPointSchema),
    latency: z.array(LatencyPointSchema),
    pareto: z.array(ParetoPointSchema),
  })
  .strict()
  .superRefine((dataset, ctx) => {
    const seen = new Set();
    dataset.groups.forEach((group, index) => {
      if (seen.has(group.id)) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['groups', index, 'id'],
          message: `duplicate group id "${group.id}"`,
        });
      }
      seen.add(group.id);
    });

    dataset.runs.forEach((run, index) => {
      if (!seen.has(run.groupId)) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['runs', index, 'groupId'],
          message: `run "${run.id}" references unknown group "${run.groupId}"`,
        });
      }
    });
  });

/** @typedef {import('zod').infer<typeof BenchmarkDatasetSchema>} BenchmarkDataset */
/** @typedef {import('zod').infer<typeof BenchmarkRunSchema>} BenchmarkRun */
