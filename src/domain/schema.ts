/**
 * Type bridge between the runtime Zod contracts (`schemas/*.js`) and the app.
 * The schemas are the single source of truth; nothing here redefines a field.
 */
import type { z } from 'zod';
import {
  BenchmarkDatasetSchema,
  BenchmarkRunSchema,
  EvidenceArtifactSchema,
  EvidenceIndexSchema,
  ExperimentRecordSchema,
  ManifestSchema,
  MetricDefinitionSchema,
  PublicationIndexSchema,
  PublicationSchema,
  ResearchSchema,
  RoadmapStageSchema,
} from '../../schemas/index.js';

export type Manifest = z.infer<typeof ManifestSchema>;
export type ResearchDocument = z.infer<typeof ResearchSchema>;
export type BenchmarkDataset = z.infer<typeof BenchmarkDatasetSchema>;
export type BenchmarkRun = z.infer<typeof BenchmarkRunSchema>;
export type BenchmarkGroup = BenchmarkDataset['groups'][number];
export type PublicationIndex = z.infer<typeof PublicationIndexSchema>;
export type Publication = z.infer<typeof PublicationSchema>;
export type EvidenceIndex = z.infer<typeof EvidenceIndexSchema>;
export type EvidenceArtifact = z.infer<typeof EvidenceArtifactSchema>;
export type ExperimentRecord = z.infer<typeof ExperimentRecordSchema>;
export type MetricDefinition = z.infer<typeof MetricDefinitionSchema>;
export type RoadmapStage = z.infer<typeof RoadmapStageSchema>;

export type ResearchEntry = Manifest['researches'][number];
export type PlannedResearch = Manifest['planned'][number];

export {
  BenchmarkDatasetSchema,
  EvidenceIndexSchema,
  ManifestSchema,
  PublicationIndexSchema,
  ResearchSchema,
};
