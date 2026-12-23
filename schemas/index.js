/**
 * HD2Lab Research Hub — data contracts (Zod, ESM + JSDoc).
 *
 * Single source for:
 *   - public/data/progress-board.json   (the three-project progress board)
 *   - public/data/docs/catalog.json     (the curated document catalog)
 *
 * Used by scripts/validate-data.mjs, the unit tests and the browser QA runner.
 */
import { z } from 'zod';

export const SITE_STEPS = ['설계', '구현', '통합', '검증', '배포'];
export const PROJECT_STATUSES = ['active', 'verify', 'hold', 'done'];

const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const DATE_TIME_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})$/;
const ID_RE = /^[a-z0-9][a-z0-9-]{1,30}$/;

const dateString = z.string().regex(DATE_RE, 'YYYY-MM-DD 형식이어야 합니다');
const dateTimeString = z.string().regex(DATE_TIME_RE, 'ISO 8601 날짜·시각이어야 합니다');
const idString = z.string().regex(ID_RE, '소문자·숫자·하이픈 ID여야 합니다');
const text = (max) => z.string().trim().min(1).max(max);

export const SiteSchema = z
  .object({
    name: text(60),
    title: text(80),
    description: text(220),
    updatedAt: dateTimeString,
    timezone: z.literal('Asia/Seoul'),
    revision: text(20),
  })
  .strict();

export const ProjectSchema = z
  .object({
    id: idString,
    name: text(24),
    tagline: text(60),
    description: text(200),
    status: z.enum(PROJECT_STATUSES),
    statusLabel: text(16),
    statusNote: text(60),
    stage: z.number().int().min(0).max(SITE_STEPS.length - 1),
    stageLabel: text(60),
    blockers: z.array(text(120)).min(1).max(4),
    updatedAt: dateString,
    updatedNote: text(60),
    docId: idString,
  })
  .strict();

export const SummaryRowSchema = z
  .object({
    projectId: idString,
    stage: text(60),
    recent: text(300),
    blocked: text(200),
    next: text(300),
  })
  .strict();

export const MilestoneSchema = z
  .object({
    date: dateString,
    projectId: idString,
    title: text(80),
    detail: text(240),
  })
  .strict();

export const ProgressBoardSchema = z
  .object({
    schemaVersion: text(12),
    site: SiteSchema,
    steps: z.array(text(12)).length(SITE_STEPS.length),
    projects: z.array(ProjectSchema).length(3),
    summary: z.array(SummaryRowSchema).length(3),
    milestones: z.array(MilestoneSchema).min(1).max(30),
    notes: z.array(text(200)).min(1).max(6),
  })
  .strict();

export const GroupSchema = z
  .object({
    id: idString,
    label: text(24),
  })
  .strict();

export const DocMetaSchema = z
  .object({
    id: idString,
    groupId: idString,
    title: text(60),
    summary: text(200),
    file: z.string().regex(/^[a-z0-9][a-z0-9-]*\.md$/, '문서 파일은 소문자 .md 파일명이어야 합니다'),
    updatedAt: dateString,
    tags: z.array(text(20)).min(1).max(5),
  })
  .strict();

export const DocsCatalogSchema = z
  .object({
    schemaVersion: text(12),
    groups: z.array(GroupSchema).min(1),
    docs: z.array(DocMetaSchema).min(1),
  })
  .strict();

/** Legacy / jargon strings that must not come back into the public board. */
const FORBIDDEN_BOARD_TERMS = [
  { pattern: /\bR-00\d\b/, label: 'legacy research track id (R-00x)' },
  { pattern: /Mission Control/i, label: 'Mission Control' },
  { pattern: /\bHF\d{2}\b/, label: 'internal HF code' },
  { pattern: /\bPhase\s*\d/i, label: 'internal Phase code' },
  { pattern: /\bWO-[A-Z0-9]/i, label: 'work-order id' },
  { pattern: /\b[0-9a-f]{40}\b/i, label: 'commit hash' },
  { pattern: /\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})\b/, label: 'private network address' },
  { pattern: /(?:https?:\/\/)?(?:[a-z0-9-]+\.)*duckdns\.org/i, label: 'private host' },
];

function collectStrings(value, path = '', out = []) {
  if (typeof value === 'string') out.push({ path, value });
  else if (Array.isArray(value)) value.forEach((item, index) => collectStrings(item, `${path}[${index}]`, out));
  else if (value && typeof value === 'object') {
    for (const [key, item] of Object.entries(value)) collectStrings(item, path ? `${path}.${key}` : key, out);
  }
  return out;
}

/**
 * Cross-document rules for the progress board.
 * @param {z.infer<typeof ProgressBoardSchema>} board
 * @param {z.infer<typeof DocsCatalogSchema>} [catalog]
 * @returns {{level: 'error'|'warning'|'info', code: string, path: string, message: string}[]}
 */
export function validateBoard(board, catalog) {
  const issues = [];
  const push = (level, code, path, message) => issues.push({ level, code, path, message });

  const projectIds = board.projects.map((project) => project.id);
  if (new Set(projectIds).size !== projectIds.length) {
    push('error', 'duplicate-project', 'projects', '프로젝트 ID가 중복됩니다');
  }

  const docIds = new Set(catalog ? catalog.docs.map((doc) => doc.id) : []);
  for (const project of board.projects) {
    if (catalog && !docIds.has(project.docId)) {
      push('error', 'missing-doc', `projects.${project.id}.docId`, `문서함에 없는 문서를 가리킵니다: ${project.docId}`);
    }
    if (project.status === 'verify' && !project.blockers.length) {
      push('error', 'verify-without-blockers', `projects.${project.id}`, '검증 대기 상태에는 확인 필요 항목이 있어야 합니다');
    }
  }

  const summaryIds = board.summary.map((row) => row.projectId);
  for (const id of projectIds) {
    const count = summaryIds.filter((item) => item === id).length;
    if (count !== 1) push('error', 'summary-coverage', 'summary', `${id} 통합 현황표 행이 정확히 1개여야 합니다 (현재 ${count}개)`);
  }
  for (const id of summaryIds) {
    if (!projectIds.includes(id)) push('error', 'summary-unknown-project', 'summary', `알 수 없는 프로젝트: ${id}`);
  }

  let previous = '9999-99-99';
  board.milestones.forEach((milestone, index) => {
    if (!projectIds.includes(milestone.projectId)) {
      push('error', 'milestone-unknown-project', `milestones[${index}]`, `알 수 없는 프로젝트: ${milestone.projectId}`);
    }
    if (milestone.date > previous) {
      push('error', 'milestone-order', `milestones[${index}]`, '마일스톤은 날짜 내림차순이어야 합니다');
    }
    previous = milestone.date;
  });

  if (board.steps.join('|') !== SITE_STEPS.join('|')) {
    push('error', 'steps', 'steps', `단계 이름이 기준(${SITE_STEPS.join(' → ')})과 다릅니다`);
  }

  for (const entry of collectStrings(board)) {
    for (const rule of FORBIDDEN_BOARD_TERMS) {
      if (rule.pattern.test(entry.value)) {
        push('error', 'public-copy', entry.path, `공개 문구에 쓸 수 없는 표현(${rule.label})이 있습니다`);
      }
    }
  }

  return issues;
}

/**
 * Cross-document rules for the document catalog.
 * @param {z.infer<typeof DocsCatalogSchema>} catalog
 * @param {Record<string, string>} sources  file name → markdown body
 */
export function validateDocsCatalog(catalog, sources) {
  const issues = [];
  const push = (level, code, path, message) => issues.push({ level, code, path, message });

  const groupIds = new Set(catalog.groups.map((group) => group.id));
  if (groupIds.size !== catalog.groups.length) push('error', 'duplicate-group', 'groups', '그룹 ID가 중복됩니다');

  const seen = new Set();
  const files = new Set();
  for (const doc of catalog.docs) {
    if (seen.has(doc.id)) push('error', 'duplicate-doc', `docs.${doc.id}`, '문서 ID가 중복됩니다');
    seen.add(doc.id);
    if (files.has(doc.file)) push('error', 'duplicate-file', `docs.${doc.id}`, `같은 파일을 두 문서가 가리킵니다: ${doc.file}`);
    files.add(doc.file);
    if (!groupIds.has(doc.groupId)) push('error', 'unknown-group', `docs.${doc.id}.groupId`, `없는 그룹: ${doc.groupId}`);

    const body = sources[doc.file];
    if (body === undefined) {
      push('error', 'missing-file', `docs.${doc.id}.file`, `문서 파일이 없습니다: ${doc.file}`);
      continue;
    }
    if (body.trim().length < 120) push('error', 'short-doc', `docs.${doc.id}.file`, '문서 내용이 너무 짧습니다');
    if (!/^#\s+\S/m.test(body)) push('error', 'missing-heading', `docs.${doc.id}.file`, '문서에 제목(#)이 없습니다');
    if (!/^##\s+\S/m.test(body)) push('warning', 'missing-section', `docs.${doc.id}.file`, '문서에 소섹션(##)이 없습니다');
  }

  for (const group of catalog.groups) {
    if (!catalog.docs.some((doc) => doc.groupId === group.id)) {
      push('warning', 'empty-group', `groups.${group.id}`, '문서가 없는 그룹입니다');
    }
  }

  return issues;
}

export const schemas = {
  SiteSchema,
  ProjectSchema,
  SummaryRowSchema,
  MilestoneSchema,
  ProgressBoardSchema,
  GroupSchema,
  DocMetaSchema,
  DocsCatalogSchema,
};
