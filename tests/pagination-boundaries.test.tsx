// @vitest-environment jsdom
import { act } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { ContextPanel } from '../src/components/ContextPanel';
import { DrawerProvider } from '../src/app/drawers';

/**
 * WP-05 boundary proof at the rendered level: 0 / 1 / 10 / 11 / 25 / 100 rows
 * all stay inside the ten-row page and the footer reports the real range.
 * The same cases are asserted for the pure helper in tests/hf02.test.ts.
 */
let container: HTMLDivElement;
let root: Root;

beforeEach(() => {
  (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
  container = document.createElement('div');
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

function renderPanel(total: number) {
  const items = Array.from({ length: total }, (_, index) => ({
    id: `R-${String(index + 1).padStart(3, '0')}`,
    label: `Item ${index + 1}`,
    updatedAt: '2026-12-01',
  }));
  act(() => {
    root.render(
      <MemoryRouter>
        <DrawerProvider>
          <ContextPanel title="Boundary" items={items} collection="boundary" activeId="R-001" />
        </DrawerProvider>
      </MemoryRouter>,
    );
  });
  const rows = container.querySelectorAll('[data-hf02-item]');
  const pagination = container.querySelector('[data-hf02-pagination]');
  return {
    rows: rows.length,
    total: Number(pagination?.getAttribute('data-total')),
    pages: Number(pagination?.getAttribute('data-pages')),
    page: Number(pagination?.getAttribute('data-page')),
    label: pagination?.querySelector('.pagination__range')?.textContent ?? '',
    nextDisabled: (pagination?.querySelector('[aria-label="다음 페이지"]') as HTMLButtonElement | null)?.disabled ?? true,
  };
}

describe.each([0, 1, 10, 11, 25, 100])('pagination boundary (%i rows)', (total) => {
  it('renders at most ten rows and reports the range', () => {
    const state = renderPanel(total);
    expect(state.rows).toBe(Math.min(10, total));
    expect(state.total).toBe(total);
    expect(state.pages).toBe(Math.max(1, Math.ceil(total / 10)));
    expect(state.label).toBe(total === 0 ? '0 of 0' : `1–${Math.min(10, total)} of ${total}`);
  });

  it('walks every page without exceeding ten rows', () => {
    const pages = Math.max(1, Math.ceil(total / 10));
    renderPanel(total);
    for (let page = 0; page < pages; page += 1) {
      const rows = container.querySelectorAll('[data-hf02-item]').length;
      expect(rows).toBeLessThanOrEqual(10);
      const next = container.querySelector('[aria-label="다음 페이지"]') as HTMLButtonElement | null;
      if (page < pages - 1) {
        act(() => next?.click());
      }
    }
  });
});
