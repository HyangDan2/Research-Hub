import { z } from 'zod';
import {
  Id,
  IsoDateTime,
  NonEmpty,
  PublicPath,
  ResearchPhaseStatus,
  SchemaVersion,
  Slug,
} from './common.js';

/** One research project that owns concrete data files under `public/data/`. */
export const ResearchEntrySchema = z.object({
  id: Id,
  slug: Slug,
  title: NonEmpty,
  shortTitle: NonEmpty,
  status: ResearchPhaseStatus,
  path: PublicPath,
  benchmarkPath: PublicPath,
  publicationsPath: PublicPath,
  evidencePath: PublicPath,
  architecturePath: PublicPath.optional(),
});

/** Research that exists only as a planned structure — no data files, no results. */
export const PlannedResearchSchema = z.object({
  id: Id,
  title: NonEmpty,
  shortTitle: NonEmpty,
  status: z.literal('planned'),
  note: NonEmpty,
});

export const ManifestSchema = z.object({
  schemaVersion: SchemaVersion,
  generatedAt: IsoDateTime,
  site: z.object({
    name: NonEmpty,
    revision: NonEmpty,
    slogan: z.literal('Beyond Dimensions.'),
    hqUrl: NonEmpty,
  }),
  researches: z.array(ResearchEntrySchema).min(1),
  planned: z.array(PlannedResearchSchema),
});

/** @typedef {import('zod').infer<typeof ManifestSchema>} Manifest */
