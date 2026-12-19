/** Single source for the workspaces (UI-02) and the route table (QA-18). */

export interface NavItem {
  id: string;
  label: string;
  path: string;
}

export const NAV_ITEMS: NavItem[] = [
  { id: 'overview', label: 'Overview', path: '/overview' },
  { id: 'research', label: 'Research', path: '/research' },
  { id: 'benchmarks', label: 'Benchmarks', path: '/benchmarks' },
  { id: 'publications', label: 'Publications', path: '/publications' },
  { id: 'evidence', label: 'Evidence', path: '/evidence' },
  { id: 'roadmap', label: 'Roadmap', path: '/roadmap' },
  { id: 'mission', label: 'Mission Control', path: '/mission' },
];

/** Route patterns that must survive a direct visit and a reload (DEPLOY-01). */
export const ROUTE_PATHS = [
  '/',
  '/overview',
  '/research',
  '/research/:researchId',
  '/benchmarks',
  '/benchmarks/:researchId',
  '/publications',
  '/publications/:publicationId',
  '/evidence',
  '/evidence/:researchId',
  '/roadmap',
  '/roadmap/:researchId',
  '/mission',
  '*',
] as const;

export const HQ_URL = 'https://hyangdan2.github.io/';
export const GITHUB_URL = 'https://github.com/HyangDan2';
