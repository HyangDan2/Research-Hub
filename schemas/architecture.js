import { z } from 'zod';
import { IsoDate, NonEmpty, PublicPath, SchemaVersion, VerificationStatus } from './common.js';

const Sha = z.string().regex(/^[a-f0-9]{7,40}$/);
const Diagram = z.object({
  id: NonEmpty,
  kind: z.enum(['system', 'runtime', 'sequence', 'state', 'deployment', 'diff']),
  title: NonEmpty,
  mode: z.enum(['before', 'current', 'diff', 'target']),
  snapshot: NonEmpty,
  source: PublicPath,
  svg: PublicPath,
});
const Component = z.object({
  id: NonEmpty,
  name: NonEmpty,
  repository: NonEmpty.nullable(),
  path: NonEmpty.nullable(),
  commit: Sha.nullable(),
  responsibility: NonEmpty,
  role: z.enum(['owner', 'development-preview', 'execution-control', 'service']),
  ownedState: NonEmpty,
  ownedBudget: NonEmpty,
  interfaces: z.array(NonEmpty),
  target: NonEmpty,
  ctq: z.array(NonEmpty),
  evidence: NonEmpty,
});

export const ArchitectureSchema = z.object({
  schemaVersion: SchemaVersion,
  release: z.literal('HOLD'),
  desktop: z.enum(['BLOCKED', 'QUALIFIED']),
  repositories: z.record(Sha),
  components: z.array(Component).min(1),
  relationships: z.array(z.object({ source: NonEmpty, target: NonEmpty, label: NonEmpty })),
  snapshots: z.array(z.object({
    id: NonEmpty, label: NonEmpty, code: Sha,
    environment: z.enum(['development', 'experiment', 'production', 'proposed']),
    active: z.array(NonEmpty), owners: z.array(NonEmpty),
  })).min(1),
  diagrams: z.array(Diagram).min(1),
  changes: z.array(z.object({
    id: NonEmpty, revision: NonEmpty, date: IsoDate,
    before: NonEmpty, after: NonEmpty, target: NonEmpty,
    status: z.enum(['PENDING', 'BLOCKED', 'PARTIAL', 'COMPLETE']),
    candidate: Sha.nullable(),
    impacts: z.array(z.object({
      component: NonEmpty,
      type: z.enum(['ADDED', 'MODIFIED', 'REMOVED', 'ABSORBED', 'UNCHANGED', 'PENDING', 'BLOCKED']),
      note: NonEmpty,
    })),
  })).min(1),
  metrics: z.array(z.object({
    id: NonEmpty, label: NonEmpty, value: z.number().finite().nonnegative().nullable(),
    denominator: z.number().int().positive().nullable(), unit: z.string(), group: NonEmpty,
    evidence: NonEmpty,
  })),
  evidence: z.array(z.object({
    id: NonEmpty, label: NonEmpty, status: VerificationStatus,
    url: PublicPath.nullable(),
  })),
  blockers: z.array(NonEmpty),
});

/** @typedef {import('zod').infer<typeof ArchitectureSchema>} Architecture */
