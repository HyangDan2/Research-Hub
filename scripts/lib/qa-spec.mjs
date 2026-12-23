/**
 * Browser QA matrix — single source for scripts/qa-browser.mjs and tests.
 *
 * The progress board and the document viewer are verified at two desktop
 * widths (1440 / 1920) and one phone width (390), in both light and dark
 * themes, on the GitHub Pages subpath (/Research-Hub/).
 */
export const VIEWPORTS = [
  { name: 'desktop-1440', width: 1440, height: 900, kind: 'desktop' },
  { name: 'desktop-1920', width: 1920, height: 1080, kind: 'desktop' },
  { name: 'mobile-390', width: 390, height: 844, kind: 'mobile' },
];

export const THEMES = ['light', 'dark'];

export const ROUTES = [
  { key: 'board', hash: '#/' },
  { key: 'docs-overview', hash: '#/docs/overview' },
  { key: 'docs-hdai', hash: '#/docs/hdai' },
  { key: 'docs-chai', hash: '#/docs/chai' },
  { key: 'docs-microagent', hash: '#/docs/microagent' },
];

export const CHECK_IDS = [
  'BOARD-01',
  'BOARD-02',
  'BOARD-03',
  'DOCS-01',
  'DOCS-02',
  'DOCS-03',
  'DOCS-04',
  'THEME-01',
  'BRAND-01',
  'A11Y-01',
  'DEEP-01',
  'PUBLIC-01',
  'RUNTIME-01',
  'QA-SELF',
];
