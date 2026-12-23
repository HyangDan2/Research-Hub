import { describe, expect, it } from 'vitest';
import { NAV_ITEMS, ROUTE_PATHS, docPath } from '../src/app/navigation';
import { stepStates } from '../src/domain/schema';

describe('Research Hub routing contract', () => {
  it('exposes exactly the two views (progress board + document viewer)', () => {
    expect(NAV_ITEMS).toEqual([
      { id: 'board', label: '진행현황판', path: '/' },
      { id: 'docs', label: '문서함', path: '/docs' },
    ]);
  });

  it('keeps deep-link routes for the docs viewer', () => {
    expect(ROUTE_PATHS).toContain('/');
    expect(ROUTE_PATHS).toContain('/docs');
    expect(ROUTE_PATHS).toContain('/docs/:docId');
    expect(docPath('hdai')).toBe('/docs/hdai');
    expect(docPath('microagent')).toBe('/docs/microagent');
  });

  it('derives the five-step timeline state from the active index', () => {
    expect(stepStates(5, 3)).toEqual(['done', 'done', 'done', 'active', 'todo']);
    expect(stepStates(5, 0)).toEqual(['active', 'todo', 'todo', 'todo', 'todo']);
    expect(stepStates(5, 4)).toEqual(['done', 'done', 'done', 'done', 'active']);
  });
});
