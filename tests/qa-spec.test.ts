import { describe, expect, it } from 'vitest';
// Plain ESM helper shared with scripts/ (no bundled types).
import { ROUTES, VIEWPORTS } from '../scripts/lib/qa-spec.mjs';
import { NAV_ITEMS, ROUTE_PATHS } from '../src/app/navigation';

/**
 * The qualification matrix itself is part of the contract: §UI-05 names the nine
 * viewports and DEPLOY-01 names the deep links. If someone trims the matrix,
 * the release report would quote a narrower run than the work order allows, so
 * the matrix is asserted here rather than trusted by eye.
 */
describe('qualification matrix (UI-05 / QA-11)', () => {
  it('covers exactly the nine required viewports, largest first', () => {
    expect(VIEWPORTS.map((viewport: { width: number; height: number }) => `${viewport.width}x${viewport.height}`)).toEqual([
      '1920x1080',
      '1440x900',
      '1366x768',
      '1280x720',
      '1024x768',
      '768x1024',
      '430x932',
      '390x844',
      '320x568',
    ]);
    expect(VIEWPORTS.filter((viewport: { kind: string }) => viewport.kind === 'mobile')).toHaveLength(3);
  });

  it('keeps 390×844 and 320×568 in the mobile pass', () => {
    const mobile = VIEWPORTS.filter((viewport: { kind: string }) => viewport.kind === 'mobile').map(
      (viewport: { width: number; height: number }) => `${viewport.width}x${viewport.height}`
    );
    expect(mobile).toContain('390x844');
    expect(mobile).toContain('320x568');
  });
});

describe('deep links (DEPLOY-01 / QA-18)', () => {
  it('ships the documented hash routes', () => {
    expect(ROUTES.map((route: { hash: string }) => route.hash)).toEqual([
      '#/overview',
      '#/architecture',
      '#/research/R-001',
      '#/benchmarks/R-001',
      '#/publications',
      '#/evidence',
      '#/roadmap',
    ]);
  });

  it('has a route pattern behind every deep link', () => {
    for (const route of ROUTES) {
      const pattern = route.hash.replace(/^#/, '').replace('/R-001', '/:researchId');
      const known = ROUTE_PATHS.some((candidate) => candidate === pattern || candidate === pattern.replace('/:researchId', ''));
      expect(known).toBe(true);
    }
  });

  it('matches the navigation workspaces one to one', () => {
    expect(ROUTES.map((route: { key: string }) => route.key)).toEqual(NAV_ITEMS.map((item) => item.id));
  });
});
