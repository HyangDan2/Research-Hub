/** TypeScript shapes of the data contracts in `schemas/index.js`. */

export type ProjectStatus = 'active' | 'verify' | 'hold' | 'done';

export interface BoardSite {
  name: string;
  title: string;
  description: string;
  updatedAt: string;
  timezone: string;
  revision: string;
}

export interface BoardProject {
  id: string;
  name: string;
  tagline: string;
  description: string;
  status: ProjectStatus;
  statusLabel: string;
  statusNote: string;
  stage: number;
  stageLabel: string;
  blockers: string[];
  updatedAt: string;
  updatedNote: string;
  docId: string;
}

export interface BoardSummaryRow {
  projectId: string;
  stage: string;
  recent: string;
  blocked: string;
  next: string;
}

export interface BoardMilestone {
  date: string;
  projectId: string;
  title: string;
  detail: string;
}

export interface ProgressBoard {
  schemaVersion: string;
  site: BoardSite;
  steps: string[];
  projects: BoardProject[];
  summary: BoardSummaryRow[];
  milestones: BoardMilestone[];
  notes: string[];
}

export interface DocGroup {
  id: string;
  label: string;
}

export interface DocMeta {
  id: string;
  groupId: string;
  title: string;
  summary: string;
  file: string;
  updatedAt: string;
  tags: string[];
}

export interface DocsCatalog {
  schemaVersion: string;
  groups: DocGroup[];
  docs: DocMeta[];
}

export interface BoardDataset {
  baseUrl: string;
  board: ProgressBoard;
  catalog: DocsCatalog;
}

export type StepState = 'done' | 'active' | 'todo';

/** Steps before the active index are done, the active one is current, later ones are todo. */
export function stepStates(total: number, activeIndex: number): StepState[] {
  return Array.from({ length: total }, (_, index) => {
    if (index < activeIndex) return 'done';
    if (index === activeIndex) return 'active';
    return 'todo';
  });
}
