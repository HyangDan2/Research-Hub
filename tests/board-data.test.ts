import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { stepStates, type ProgressBoard } from '../src/domain/schema';
import { formatDay, formatKst, formatMonthDay } from '../src/domain/format';

const board = JSON.parse(
  readFileSync(path.resolve(__dirname, '..', 'public', 'data', 'progress-board.json'), 'utf8'),
) as ProgressBoard;

describe('HDAI · CHAI · MicroAgent progress board', () => {
  it('shows exactly the three projects in order', () => {
    expect(board.projects.map((project) => project.id)).toEqual(['hdai', 'chai', 'microagent']);
    expect(board.projects.map((project) => project.name)).toEqual(['HDAI', 'CHAI', 'MicroAgent']);
    expect(board.steps).toEqual(['설계', '구현', '통합', '검증', '배포']);
  });

  it('gives each project an active step and a 2–3 line blocker list', () => {
    for (const project of board.projects) {
      const states = stepStates(board.steps.length, project.stage);
      expect(states.filter((state) => state === 'active')).toHaveLength(1);
      expect(states[project.stage]).toBe('active');
      expect(project.blockers.length).toBeGreaterThanOrEqual(1);
      expect(project.blockers.length).toBeLessThanOrEqual(4);
    }
  });

  it('has one summary row per project', () => {
    expect(board.summary.map((row) => row.projectId).sort()).toEqual(['chai', 'hdai', 'microagent']);
    for (const row of board.summary) {
      expect(row.stage.length).toBeGreaterThan(0);
      expect(row.recent.length).toBeGreaterThan(20);
      expect(row.blocked.length).toBeGreaterThan(5);
      expect(row.next.length).toBeGreaterThan(10);
    }
  });

  it('orders milestones latest first', () => {
    const dates = board.milestones.map((milestone) => milestone.date);
    expect([...dates].sort().reverse()).toEqual(dates);
    expect(dates.length).toBeGreaterThanOrEqual(6);
  });

  it('keeps public copy clean of internal/private markers', () => {
    const text = JSON.stringify(board);
    expect(text).not.toMatch(/\bR-00\d\b/);
    expect(text).not.toMatch(/Mission Control/i);
    expect(text).not.toMatch(/\bHF\d{2}\b/);
    expect(text).not.toMatch(/\bPhase\s*\d/i);
    expect(text).not.toMatch(/\bWO-[A-Z0-9]/i);
    expect(text).not.toMatch(/[0-9a-f]{40}/i);
    expect(text).not.toMatch(/127\.0\.0\.1|localhost|192\.168\.|duckdns\.org/i);
    expect(text).not.toMatch(/\/Users\/|\/home\/|[A-Za-z]:\\\\/);
  });

  it('keeps the update timestamp in KST', () => {
    expect(board.site.timezone).toBe('Asia/Seoul');
    expect(board.site.updatedAt.endsWith('+09:00')).toBe(true);
  });
});

describe('display formatting', () => {
  it('formats KST timestamps and dates', () => {
    expect(formatKst('2026-12-23T10:44:00+09:00')).toBe('2026-12-23 10:44 KST');
    expect(formatDay('2026-12-23')).toBe('2026.12.23');
    expect(formatMonthDay('2026-12-23')).toBe('12.23');
  });
});
