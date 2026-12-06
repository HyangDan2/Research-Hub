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

  it('renders the workspace tabs', async () => {
    await render();
    const tabs = Array.from(container.querySelectorAll('.nav-tab')).map((node) => node.textContent);
    expect(tabs).toEqual(['Overview', 'Architecture', 'Research', 'Benchmarks', 'Publications', 'Evidence', 'Roadmap']);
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
  });

  it('renders the research workspace without an id in the URL', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/research';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();
    const text = container.textContent ?? '';
    expect(text).toContain('Intelligence Augmentation through Agent Orchestration');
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
    expect(container.querySelectorAll('.data-table').length).toBeGreaterThan(0);
  });
});
