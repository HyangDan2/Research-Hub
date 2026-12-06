// @vitest-environment jsdom
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { HashRouter } from 'react-router-dom';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../src/App';
import { DataProvider } from '../src/app/DataProvider';


function rootPath(url: string): string | null {
  let pathname: string;
  try {
    pathname = new URL(url, 'https://hyangdan2.github.io').pathname;
  } catch {
    return null;
  }
  let relative = pathname.replace(/^\//, '');
  if (relative.startsWith('Research-Hub/')) relative = relative.slice('Research-Hub/'.length);
  if (relative.length === 0 || relative.includes('..')) return null;
  return path.join(process.cwd(), 'public', relative);
}

let container: HTMLDivElement;
let root: Root;

async function settle(times = 6) {
  for (let index = 0; index < times; index += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 10));
    });
  }
}

beforeEach(async () => {
  (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
  localStorage.clear();
  document.documentElement.setAttribute('data-theme', 'light');
  window.location.hash = '#/overview';

  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const file = rootPath(url);
      if (!file) return new Response('not found', { status: 404 });
      try {
        const body = readFileSync(file, 'utf8');
        return new Response(body, { status: 200, headers: { 'content-type': file.endsWith('.json') ? 'application/json' : 'text/markdown' } });
      } catch {
        return new Response('not found', { status: 404 });
      }
    }),
  );

  const host = document.createElement('div');
  host.id = 'root';
  document.body.appendChild(host);
  container = host;
  root = createRoot(host);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
  vi.unstubAllGlobals();
});

async function render() {
  act(() => {
    root.render(
      <HashRouter>
        <DataProvider>
          <App />
        </DataProvider>
      </HashRouter>,
    );
  });
  await settle();
}

describe('application shell renders against the published dataset', () => {
  it('loads the dataset and shows the Overview workspace', async () => {
    await render();
    const text = container.textContent ?? '';
    expect(text).toContain('Research Hub');
    expect(text).toContain('Benchmark Pending');
    expect(text).toContain('HDAI Intelligence Scorecard');
    expect(text).toContain('N/A');
    expect(text).toContain('Beyond Dimensions.');
  });

  it('renders the six workspace tabs', async () => {
    await render();
    const tabs = Array.from(container.querySelectorAll('.nav-tab')).map((node) => node.textContent);
    expect(tabs).toEqual(['Overview', 'Research', 'Benchmarks', 'Publications', 'Evidence', 'Roadmap']);
  });

  it('keeps the header to a single menu control and a compact context bar', async () => {
    await render();
    expect(container.querySelectorAll('.menu-button').length).toBe(1);
    const bar = container.querySelector('.context-bar');
    expect(bar).not.toBeNull();
    // one row: the primary status badge may not wrap into a second line
    const badges = bar?.querySelectorAll('.badge') ?? [];
    expect(badges.length).toBeLessThanOrEqual(1);
    expect(bar?.querySelector('.context-bar__info')).not.toBeNull();
    expect(container.querySelector('.detail-head')).toBeNull();
  });

  it('keeps the official brand lockup and a theme slot for the runtime', async () => {
    await render();
    expect(container.querySelector('.brand .mark')).not.toBeNull();
    expect(container.querySelector('.brand-name')?.textContent).toBe('HD2Lab');
    expect(container.querySelector('.brand em')?.textContent).toBe('Research Hub');
    expect(container.querySelector('[data-hd2-theme-slot]')).not.toBeNull();
  });

  it('renders the empty radar grid without a polygon', async () => {
    await render();
    expect(container.querySelector('.radar__grid')).not.toBeNull();
    expect(container.querySelector('.radar__grid polygon')).not.toBeNull();
    expect(container.querySelector('.legend__value.is-missing')).not.toBeNull();
  });

  it('renders the publication archive without an id in the URL', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/publications';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();
    const text = container.textContent ?? '';
    expect(text).toContain('HDAI Research Protocol');
    expect(container.querySelector('.reader__scroll')).not.toBeNull();
    expect(container.querySelector('.archive__list')).not.toBeNull();
  });

  it('opens the archive reader as its own view for a document id', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/publications/PR-001';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();
    expect(container.querySelector('.archive--reading')).not.toBeNull();
    expect(container.querySelector('.context-bar__back')?.getAttribute('href')).toBe('#/publications');
  });

  it('renders the research workspace without an id in the URL', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/research';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();
    const text = container.textContent ?? '';
    expect(text).toContain('How much intelligence can orchestration add to an identical LLM?');
    expect(container.querySelector('.subnav-row')).not.toBeNull();
    expect(container.querySelectorAll('.subnav__item').length).toBe(6);
  });

  it('lists the planned research programs inside the context details', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/research/R-001';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();
    const info = container.querySelector<HTMLButtonElement>('.context-bar__info');
    expect(info).not.toBeNull();
    await act(async () => {
      info?.click();
    });
    await settle(2);
    const text = document.body.textContent ?? '';
    expect(text).toContain('Statelia');
    expect(text).toContain('LUMINÉA');
  });

  it('navigates to a deep-linked benchmark workspace', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/benchmarks/R-001';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();

    const text = container.textContent ?? '';
    expect(text).toContain('Benchmark Pending');
    expect(text).toContain('Basic Agent');
    expect(text).toContain('AGCore Full Intelligence');
    // the comparison view keeps every group column on screen as a grid
    const grid = container.querySelector('.metric-grid');
    expect(grid).not.toBeNull();
    expect(grid?.querySelectorAll('.metric-grid__row').length).toBe(6);
    expect(grid?.textContent).toContain('N/A');
  });

  it('draws no fake zero marker on an unmeasured radar', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/benchmarks/R-001';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();
    const grid = container.querySelector('.radar__grid');
    expect(grid).not.toBeNull();
    expect(grid?.querySelectorAll('polygon').length).toBe(5); // five rings, no data polygon
    expect(grid?.querySelectorAll('circle').length).toBe(0); // no centre-zero marker
    expect(container.querySelector('.legend__value.is-missing')).not.toBeNull();
    expect(container.querySelector('.radar__chart')).toBeNull();
  });
});
