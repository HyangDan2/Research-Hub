import { describe, expect, it } from 'vitest';
import { matchRoutes } from 'react-router-dom';
import { NAV_ITEMS, ROUTE_PATHS } from '../src/app/navigation';

const patterns = ROUTE_PATHS.filter((path) => path !== '*').map((path) => ({ path }));

/** Deep links from DEPLOY-01 that must survive a direct visit and a reload. */
const DEEP_LINKS: Array<[string, string]> = [
  ['/overview', '/overview'],
  ['/', '/'],
  ['/research/R-001', '/research/:researchId'],
  ['/benchmarks/R-001', '/benchmarks/:researchId'],
  ['/publications', '/publications'],
  ['/publications/PR-001', '/publications/:publicationId'],
  ['/evidence', '/evidence'],
  ['/roadmap', '/roadmap'],
  ['/mission', '/mission'],
];

describe('hash routing (QA-18)', () => {
  it.each(DEEP_LINKS)('resolves %s to %s', (url, pattern) => {
    const match = matchRoutes(patterns, url);
    expect(match?.[0]?.route.path).toBe(pattern);
    expect(match?.[0]?.params).toBeDefined();
  });

  it('parses the research id from a deep link', () => {
    const match = matchRoutes(patterns, '/research/R-001');
    expect(match?.[0]?.params.researchId).toBe('R-001');
  });

  it('parses the publication id from a deep link', () => {
    const match = matchRoutes(patterns, '/publications/PR-002');
    expect(match?.[0]?.params.publicationId).toBe('PR-002');
  });

  it('leaves unknown paths to the not-found route', () => {
    expect(matchRoutes(patterns, '/unknown')).toBeNull();
  });
});

describe('top navigation (UI-02)', () => {
  it('has exactly the six required workspaces in order', () => {
    expect(NAV_ITEMS.map((item) => item.label)).toEqual([
      'Overview',
      'Research',
      'Benchmarks',
      'Publications',
      'Evidence',
      'Roadmap',
      'Mission Control',
    ]);
  });

  it('routes every menu item to a registered path', () => {
    for (const item of NAV_ITEMS) {
      expect(ROUTE_PATHS).toContain(item.path);
    }
  });
});
