import { describe, expect, it } from 'vitest';
import { CHECK_IDS, ROUTES, THEMES, VIEWPORTS } from '../scripts/lib/qa-spec.mjs';

describe('browser QA matrix', () => {
  it('covers 1440 / 1920 desktop and 390 mobile in both themes', () => {
    expect(VIEWPORTS.map((viewport: { width: number; height: number }) => `${viewport.width}x${viewport.height}`)).toEqual([
      '1440x900',
      '1920x1080',
      '390x844',
    ]);
    expect(THEMES).toEqual(['light', 'dark']);
  });

  it('opens the progress board and the document viewer deep links', () => {
    expect(ROUTES[0]).toEqual({ key: 'board', hash: '#/' });
    expect(ROUTES.map((route: { hash: string }) => route.hash)).toContain('#/docs/overview');
    expect(ROUTES.some((route: { hash: string }) => route.hash === '#/docs/hdai')).toBe(true);
    expect(ROUTES.some((route: { hash: string }) => route.hash === '#/docs/microagent')).toBe(true);
  });

  it('keeps the mandatory checks', () => {
    for (const id of ['BOARD-01', 'BOARD-02', 'BOARD-03', 'DOCS-01', 'DOCS-02', 'DOCS-03', 'DOCS-04', 'THEME-01', 'PUBLIC-01', 'QA-SELF']) {
      expect(CHECK_IDS).toContain(id);
    }
    expect(CHECK_IDS).toHaveLength(14);
  });
});
