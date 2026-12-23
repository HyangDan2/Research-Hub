/** Single source for the two views of Research Hub and the route table. */

export interface NavItem {
  id: string;
  label: string;
  path: string;
}

export const HQ_URL = 'https://hyangdan2.github.io/';
export const GITHUB_URL = 'https://github.com/HyangDan2/Research-Hub';

export const NAV_ITEMS: NavItem[] = [
  { id: 'board', label: '진행현황판', path: '/' },
  { id: 'docs', label: '문서함', path: '/docs' },
];

/** Route patterns that must survive a direct visit and a reload (hash router). */
export const ROUTE_PATHS = ['/', '/docs', '/docs/:docId', '*'] as const;

/** The project tabs that open the document viewer from a board card. */
export function docPath(docId: string): string {
  return `/docs/${docId}`;
}
