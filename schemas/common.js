/**
 * Shared primitives for every Research Hub data contract (schemaVersion 1.0).
 *
 * These schemas are plain ESM JavaScript so the same source can be imported by
 * the TypeScript app and by `node scripts/validate-data.mjs` without a build
 * step. Types are inferred in `src/domain/schema.ts`.
 */
import { z } from 'zod';

export const SCHEMA_VERSION = '1.1';
/** 1.0 files stay readable; 1.1 adds the last-updated contract fields (WP-06). */
export const SCHEMA_VERSION_VALUES = ['1.0', '1.1'];

export const SchemaVersion = z.enum(SCHEMA_VERSION_VALUES);

/** `R-001`, `E-001`, `PR-001`, `BR-001`, `EV-001` */
export const Id = z
  .string()
  .regex(/^[A-Z]{1,4}-\d{3}$/, 'must look like R-001 / PR-001 / E-001');

/** `R-001-HDAI` — directory-safe slug. */
export const Slug = z.string().regex(/^[A-Za-z0-9][A-Za-z0-9-]*$/);

export const NonEmpty = z.string().trim().min(1);

export const NullableString = z.string().trim().min(1).nullable();

export const IsoDate = z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'must be YYYY-MM-DD');

export const IsoDateTime = z.string().datetime({ offset: true });

/** A calendar date or a full date-time with offset — both are ISO 8601 (WP-06). */
export const IsoTimestamp = z.union([IsoDate, IsoDateTime]);

/** Relative path inside `public/` (never absolute, never a URL). */
export const PublicPath = z
  .string()
  .trim()
  .min(1)
  .refine((value) => !value.startsWith('/'), 'must be relative to public/')
  .refine((value) => !/^[a-z]+:\/\//i.test(value), 'must not be an absolute URL')
  .refine((value) => !value.includes('..'), 'must not traverse outside public/');

/** A normalised metric on the 0–100 scale, or null when not measured. */
export const Measurement = z.number().finite().min(0).max(100).nullable();

export const NullableNumber = z.number().finite().nullable();

export const Sha256 = z.string().regex(/^[a-f0-9]{64}$/, 'must be a lowercase sha256 hex digest');

export const MetricId = NonEmpty;

export const DimensionId = NonEmpty;

/** Chart differentiation must never rely on colour alone (BENCH-02). */
export const LineStyle = z.enum(['solid', 'dashed', 'dotted']);
export const MarkerShape = z.enum(['circle', 'triangle', 'diamond', 'rect']);

export const VerificationStatus = z.enum(['verified', 'pending', 'failed', 'not-verified']);
export const ExperimentStatus = z.enum(['planned', 'running', 'completed', 'failed', 'aborted']);
export const RunStatus = z.enum(['planned', 'running', 'completed', 'failed']);
export const BenchmarkStatus = z.enum(['pending', 'partial', 'complete', 'error']);
export const DevelopmentStatus = z.enum(['complete', 'in-progress', 'not-started']);
export const ResearchStatus = z.enum(['verified', 'pending', 'not-started']);
export const ResearchPhaseStatus = z.enum(['active', 'planned', 'paused', 'completed']);

/**
 * Normalisation is defined once per metric; a score may only be shown when a
 * normalisation formula exists (BENCH-02). `null` means "not yet defined".
 */
export const Normalization = z
  .object({
    scale: z.tuple([z.number(), z.number()]),
    formula: NonEmpty,
    rationale: NonEmpty.optional(),
  })
  .nullable();
