/** @vitest-environment happy-dom */
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../src/App';
import { DataProvider } from '../src/app/DataProvider';

const DATA = path.resolve(__dirname, '..', 'public', 'data');
const boardText = readFileSync(path.join(DATA, 'progress-board.json'), 'utf8');
const catalogText = readFileSync(path.join(DATA, 'docs', 'catalog.json'), 'utf8');
const docTexts: Record<string, string> = {
  'docs/hdai.md': readFileSync(path.join(DATA, 'docs', 'hdai.md'), 'utf8'),
  'docs/microagent.md': readFileSync(path.join(DATA, 'docs', 'microagent.md'), 'utf8'),
};

let host: HTMLDivElement;
let root: Root;

function mockFetch() {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith('progress-board.json')) return new Response(boardText, { status: 200 });
    if (url.endsWith('docs/catalog.json')) return new Response(catalogText, { status: 200 });
    const docKey = Object.keys(docTexts).find((key) => url.endsWith(key));
    if (docKey) return new Response(docTexts[docKey], { status: 200 });
    return new Response('not found', { status: 404 });
  });
}

async function renderAt(route: string) {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[route]}>
        <DataProvider>
          <App />
        </DataProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30));
  });
}

beforeEach(() => {
  vi.stubGlobal('fetch', mockFetch());
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});

afterEach(() => {
  act(() => root.unmount());
  host.remove();
  vi.unstubAllGlobals();
});

describe('app render', () => {
  it('renders the progress board with three project cards, summary rows and milestones', async () => {
    await renderAt('/');
    expect(host.querySelectorAll('.project-card')).toHaveLength(3);
    expect([...host.querySelectorAll('.project-card h2')].map((node) => node.textContent)).toEqual(['HDAI', 'CHAI', 'MicroAgent']);
    expect(host.querySelectorAll('.summary-table tbody tr')).toHaveLength(3);
    expect(host.querySelectorAll('.milestone')).toHaveLength(8);
    expect(host.querySelectorAll('.nav-tab')).toHaveLength(2);
    expect(host.querySelectorAll('.step[data-step-state="active"]')).toHaveLength(3);
    expect(host.querySelector('h1')?.textContent).toContain('진행현황판');
  });

  it('links each project card to its document', async () => {
    await renderAt('/');
    const links = [...host.querySelectorAll('.project-card__foot a')].map((node) => node.getAttribute('href'));
    expect([...new Set(links)]).toEqual(['/docs/hdai', '/docs/chai', '/docs/microagent']);
  });

  it('renders the document viewer with sidebar, article and TOC', async () => {
    await renderAt('/docs/hdai');
    expect(host.querySelector('.doc-title')?.textContent).toBe('HDAI 현황 & 로드맵');
    expect(host.querySelectorAll('.docs-nav__link.is-active')).toHaveLength(1);
    expect(host.querySelector('.markdown-body')?.innerHTML).toContain('task-list');
    expect(host.querySelectorAll('.doc-toc .toc-link').length).toBeGreaterThan(2);
    expect(host.querySelector('.markdown-body h1')).toBeNull();
    expect(host.querySelector('.markdown-body')?.textContent).toContain('독립형 데스크톱 에이전트');
    expect(host.querySelector('.markdown-body h2')?.id).toBe('현재-위치');
  });

  it('renders code blocks with a copy button and table wrapper', async () => {
    await renderAt('/docs/microagent');
    expect(host.querySelector('.doc-title')?.textContent).toBe('MicroAgent 현황 & 구성');
    expect(host.querySelector('.markdown-body .md-copy')).not.toBeNull();
    expect(host.querySelector('.markdown-body .table-wrap table')).not.toBeNull();
    expect(host.querySelector('.markdown-body .md-code-lang')?.textContent).toBe('text');
  });
});
