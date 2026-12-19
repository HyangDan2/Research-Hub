/**
 * The qualification matrix as data: viewports (§UI-05) and deep links
 * (DEPLOY-01 / QA-18). `scripts/qa-browser.mjs` and `tests/qa-spec.test.ts`
 * both read this file, so the run and the contract test cannot drift apart.
 */

export const VIEWPORTS = [
  { width: 1920, height: 1080, kind: 'desktop' },
  { width: 1440, height: 900, kind: 'desktop' },
  { width: 1366, height: 768, kind: 'desktop' },
  { width: 1280, height: 720, kind: 'desktop' },
  { width: 1024, height: 768, kind: 'desktop' },
  { width: 768, height: 1024, kind: 'tablet' },
  { width: 430, height: 932, kind: 'mobile' },
  { width: 390, height: 844, kind: 'mobile' },
  { width: 320, height: 568, kind: 'mobile' },
];

export const ROUTES = [
  { key: 'overview', hash: '#/overview', heading: 'Research Hub' },
  { key: 'research', hash: '#/research/R-001', heading: 'HDAI' },
  { key: 'benchmarks', hash: '#/benchmarks/R-001', heading: 'HDAI Core Suite' },
  { key: 'publications', hash: '#/publications', heading: 'HD2Lab' },
  { key: 'evidence', hash: '#/evidence', heading: 'Evidence' },
  { key: 'research-chai', hash: '#/research/R-004', heading: 'CHAI' },
  { key: 'benchmarks-chai', hash: '#/benchmarks/R-004', heading: 'CHAI Core Suite' },
  { key: 'evidence-chai', hash: '#/evidence/R-004', heading: 'Evidence' },
  { key: 'roadmap', hash: '#/roadmap', heading: 'Roadmap' },
  { key: 'mission', hash: '#/mission', heading: 'Development Mission Control' },
];

/** Same-origin hosts the theme contract shares `localStorage['hd2-theme']` with. */
export const THEME_KEY = 'hd2-theme';
