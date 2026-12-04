import { z } from 'zod';
import {
  ExperimentStatus,
  Id,
  IsoDateTime,
  Measurement,
  MetricId,
  NonEmpty,
  NullableString,
  PublicPath,
  SchemaVersion,
  Sha256,
  VerificationStatus,
} from './common.js';

export const ExperimentRecordSchema = z
  .object({
    id: Id,
    title: NonEmpty,
    status: ExperimentStatus,
    benchmarkRunId: z.string().nullable(),
    datasetRevision: NullableString,
    modelId: NullableString,
    modelRevision: NullableString,
    agcoreRevision: NullableString,
    configHash: NullableString,
    evaluatorVersion: NullableString,
    executionEnvironment: NullableString,
    result: z
      .object({
        status: z.enum(['not-measured', 'measured', 'failed']),
        metrics: z.record(MetricId, Measurement),
      })
      .strict()
      .nullable(),
  })
  .strict();

export const EvidenceArtifactSchema = z
  .object({
    id: Id,
    experimentId: Id,
    label: NonEmpty,
    path: PublicPath,
    sha256: Sha256,
    sanitized: z.boolean(),
    verification: VerificationStatus,
    reviewedAt: IsoDateTime.nullable(),
    reviewNote: NullableString,
  })
  .strict();

export const EvidenceIndexSchema = z
  .object({
    schemaVersion: SchemaVersion,
    researchId: Id,
    updatedAt: IsoDateTime,
    experiments: z.array(ExperimentRecordSchema),
    artifacts: z.array(EvidenceArtifactSchema),
  })
  .strict();

/** @typedef {import('zod').infer<typeof EvidenceIndexSchema>} EvidenceIndex */
/** @typedef {import('zod').infer<typeof EvidenceArtifactSchema>} EvidenceArtifact */
