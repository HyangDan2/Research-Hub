import { z } from 'zod';
import { Id, IsoDate, NonEmpty, PublicPath, SchemaVersion } from './common.js';

export const SupplementarySchema = z
  .object({
    label: NonEmpty,
    path: PublicPath,
    format: z.enum(['json', 'csv', 'pdf']),
  })
  .strict();

export const PublicationSchema = z
  .object({
    id: Id,
    revision: NonEmpty,
    date: IsoDate,
    type: z.enum(['technical-report', 'protocol', 'policy', 'dataset']),
    title: NonEmpty,
    summary: NonEmpty,
    /** `draft` = reviewed internally, not a published result set. */
    status: z.enum(['draft', 'published']),
    file: PublicPath,
    researchId: Id,
    benchmarkRunIds: z.array(Id),
    evidenceIds: z.array(Id),
    supplementary: z.array(SupplementarySchema),
  })
  .strict();

export const PublicationIndexSchema = z
  .object({
    schemaVersion: SchemaVersion,
    researchId: Id,
    publications: z.array(PublicationSchema),
  })
  .strict();

/** @typedef {import('zod').infer<typeof PublicationSchema>} Publication */
