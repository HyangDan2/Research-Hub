// @vitest-environment jsdom
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { HashRouter } from 'react-router-dom';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../src/App';
import { DataProvider } from '../src/app/DataProvider';
import { PAGE_SIZE } from '../src/lib/pagination';


/** 공개 문서 인덱스를 트랙 순서대로 합친다 (DATA_CONTRACT §6·§10). */
function mergedPublications(): Array<{ id: string; updatedAt: string }> {
  return ['R-001-HDAI', 'R-004-CHAI'].flatMap((dir) => {
    const file = path.join(process.cwd(), 'public/data/research', dir, 'publications/publications.json');
    const index = JSON.parse(readFileSync(file, 'utf8')) as {
      publications: Array<{ id: string; date: string; updatedAt?: string }>;
    };
    return index.publications.map((item) => ({ id: item.id, updatedAt: item.updatedAt ?? item.date }));
  });
}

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
  // jsdom lacks ResizeObserver and a real canvas; the measured track (R-004) mounts
  // ECharts, so the harness stands in for both without touching the product code.
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  const noop = () => undefined;
  const contextStub = new Proxy(
    {},
    {
      get: (_target, prop) => {
        if (prop === 'canvas') return { width: 640, height: 400 };
        if (prop === 'measureText') return () => ({ width: 8 });
        if (prop === 'createLinearGradient' || prop === 'createRadialGradient' || prop === 'createPattern')
          return () => ({ addColorStop: noop });
        if (prop === 'getImageData') return () => ({ data: new Uint8ClampedArray(4) });
        return noop;
      },
      set: () => true,
    },
  );
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(contextStub as CanvasRenderingContext2D);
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
    /* The landing hero (and its "Benchmark Pending" chip) is removed; the state
       it carried now shows only on the scorecard badge. */
    expect(container.querySelector('.overview-hero')).toBeNull();
    expect(text).toContain('Not measured');
    expect(text).toContain('HDAI Intelligence Scorecard');
    expect(text).toContain('N/A');
    expect(text).toContain('Beyond Dimensions.');
  });

  it('renders the seven workspace tabs', async () => {
    await render();
    const tabs = Array.from(container.querySelectorAll('.nav-tab')).map((node) => node.textContent);
    expect(tabs).toEqual(['Overview', 'Research', 'Benchmarks', 'Publications', 'Evidence', 'Roadmap', 'Mission Control']);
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

    /* 목록은 두 트랙을 합쳐 최신순으로 PAGE_SIZE개씩 그리고(HF02·PAGINATION),
       id 없는 /publications는 그 첫 문서, 즉 최신 문서를 reader에 연다. */
    const documents = mergedPublications();
    const items = Array.from(
      container.querySelectorAll('[data-hf02-collection="publications"] [data-hf02-item]'),
    );
    expect(items.length).toBe(Math.min(PAGE_SIZE, documents.length));
    const dates = items.map((node) => node.getAttribute('data-updated') ?? '');
    expect(dates).toEqual([...dates].sort((left, right) => Date.parse(right) - Date.parse(left)));

    const newestId = items[0].getAttribute('data-id');
    expect(container.querySelector(`.reader__panel[aria-label="${newestId} document"]`)).not.toBeNull();
    expect(container.querySelector('.reader__scroll')).not.toBeNull();
    expect(container.textContent ?? '').toContain(`${documents.length} document(s) across 2 track(s)`);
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

  it('renders the second registered track with its own measured values', async () => {
    await render();
    await act(async () => {
      window.location.hash = '#/benchmarks/R-004';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle(8);

    const text = container.textContent ?? '';
    expect(text).toContain('CHAI Core Suite');
    expect(text).toContain('Instruction Following');
    // 실측된 축은 숫자로, 실행하지 않은 비교군은 값 없이 남는다.
    expect(text).toContain('10 dimensions');
    const cells = Array.from(container.querySelectorAll('.data-table td')).map((node) => node.textContent ?? '');
    expect(cells.some((value) => value.trim() === '100')).toBe(true);
    expect(text).toContain('Not measured');
    // 트랙 전환 nav가 같은 화면에서 다른 트랙으로 데려간다.
    const switches = Array.from(container.querySelectorAll('.subnav--tracks a')).map((node) => node.getAttribute('href'));
    expect(switches).toContain('#/benchmarks/R-001');
  });

  it('keeps unmeasured comparison arms out of the radar polygon', async () => {
    // product-level guard: pure-llm·basic-agent는 실행되지 않아 집계값을 빌리지 않는다.
    await render();
    await act(async () => {
      window.location.hash = '#/benchmarks/R-004';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle(8);
    const legend = Array.from(container.querySelectorAll('.legend__item')).map((node) => node.textContent ?? '');
    expect(legend.some((entry) => entry.includes('N/A'))).toBe(true);
  });

  it('reports the on-screen track in the status bar', async () => {
    // two tracks with different benchmark states must not be flattened into one claim.
    await render();
    expect(container.querySelector('.status-bar__meta')?.textContent).toContain('Mixed');

    await act(async () => {
      window.location.hash = '#/benchmarks/R-004';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle(8);
    expect(container.querySelector('.status-bar__meta')?.textContent).toContain('Partial');

    await act(async () => {
      window.location.hash = '#/benchmarks/R-001';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    });
    await settle();
    expect(container.querySelector('.status-bar__meta')?.textContent).toContain('Pending');
  });

  it('lists both tracks in the overview registry and merges publications', async () => {
    await render();
    const text = container.textContent ?? '';
    expect(text).toContain('Registered tracks');
    expect(text).toContain('CHAI');
    expect(text).toContain('Statelia');
    expect(text).toContain('HDAI Intelligence Scorecard');
    expect(text).toContain('6 dimensions, 0 measured');
  });
});
