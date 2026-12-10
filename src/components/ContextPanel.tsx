import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { useDrawers } from '../app/drawers';
import { updatedLabel } from '../lib/collection';
import { boundedPageSize, pageInfo, pageSlice } from '../lib/pagination';
import { useDialogFocus } from '../lib/useDialog';
import { Pagination } from './Pagination';

export interface ContextItem {
  id: string;
  label: string;
  meta?: ReactNode;
  to?: string;
  badge?: ReactNode;
  disabled?: boolean;
  /** Document revision/update date used by the latest-first contract. */
  updatedAt?: string | null;
}

/**
 * Left context drawer (WO-RH-HF02 WP-02).
 *
 * Every resolution uses the same overlay drawer: the workspace is never split
 * into a fixed sidebar, so opening or closing it moves nothing (0px layout
 * shift). It starts closed, closes on Escape, backdrop, the close button and
 * after choosing an item, and keeps the current selection marked.
 *
 * The list is paginated to at most ten rows (WP-05) and latest-first (WP-04);
 * a search field filters it and returns to page 1 on every change.
 */
export function ContextPanel({
  title,
  items,
  footer,
  onSelect,
  activeId,
  collection,
  searchable = true,
  pageSize = 10,
  emptyNote = '표시할 항목이 없습니다.',
}: {
  title: string;
  items: ContextItem[];
  footer?: ReactNode;
  onSelect?: (id: string) => void;
  activeId?: string;
  /** Machine-readable collection name for the occupancy audit. */
  collection?: string;
  searchable?: boolean;
  pageSize?: number;
  emptyNote?: string;
}) {
  const { active, close } = useDrawers();
  const open = active === 'context';
  const panelRef = useRef<HTMLElement>(null);
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(0);
  const size = boundedPageSize(pageSize);

  useDialogFocus(open, panelRef, close);

  /* A new workspace or a new search starts at the first page. */
  useEffect(() => {
    setPage(0);
  }, [query, collection, items.length]);

  useEffect(() => {
    if (!open) setQuery('');
  }, [open]);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return items;
    return items.filter((item) => {
      const haystack = `${item.id} ${item.label} ${typeof item.meta === 'string' ? item.meta : ''}`.toLowerCase();
      return haystack.includes(needle);
    });
  }, [items, query]);

  const info = pageInfo(filtered.length, page, size);
  const visible = pageSlice(filtered, info.page, size);

  return (
    <>
      <button
        type="button"
        className={`drawer-scrim ${open ? 'is-open' : ''}`}
        tabIndex={-1}
        aria-hidden={open ? undefined : 'true'}
        aria-label="목록 닫기"
        onClick={close}
      />
      <aside
        className={`context-panel ${open ? 'is-open' : ''}`}
        id="context-panel"
        data-drawer="context"
        role="dialog"
        aria-modal={open ? 'true' : undefined}
        aria-label={title}
        aria-hidden={open ? undefined : 'true'}
        ref={panelRef}
      >
        <header className="context-panel__head">
          <h2>{title}</h2>
          <button type="button" className="context-close" onClick={close} aria-label="목록 닫기" data-autofocus>
            <span aria-hidden="true">×</span>
          </button>
        </header>

        {searchable && items.length > 4 && (
          <div className="context-panel__tools">
            <label className="context-search">
              <span className="visually-hidden">{title} 검색</span>
              <input
                type="search"
                value={query}
                placeholder="검색"
                onChange={(event) => setQuery(event.target.value)}
              />
            </label>
          </div>
        )}

        <ul
          className="context-list"
          data-hf02-collection={collection ?? title.toLowerCase()}
          data-page-size={size}
        >
          {visible.map((item) => {
            const current = activeId ? item.id === activeId : false;
            const body = (
              <>
                <span className="context-item__id">{item.id}</span>
                <span className="context-item__label">{item.label}</span>
                {item.meta && <span className="context-item__meta">{item.meta}</span>}
                <span className="context-item__side">
                  {item.updatedAt !== undefined && (
                    <span className={`context-item__date ${item.updatedAt ? '' : 'is-unknown'}`}>
                      {updatedLabel(item.updatedAt)}
                    </span>
                  )}
                  {item.badge}
                </span>
              </>
            );

            if (item.disabled) {
              return (
                <li key={item.id} data-hf02-item data-id={item.id} data-updated={item.updatedAt ?? ''}>
                  <span className="context-item is-disabled" aria-disabled="true">
                    {body}
                  </span>
                </li>
              );
            }

            if (onSelect) {
              return (
                <li key={item.id} data-hf02-item data-id={item.id} data-updated={item.updatedAt ?? ''}>
                  <button
                    type="button"
                    className={`context-item ${current ? 'is-current' : ''}`}
                    onClick={() => {
                      onSelect(item.id);
                      close();
                    }}
                    aria-pressed={current}
                  >
                    {body}
                  </button>
                </li>
              );
            }

            return (
              <li key={item.id} data-hf02-item data-id={item.id} data-updated={item.updatedAt ?? ''}>
                <NavLink
                  to={item.to ?? '#'}
                  onClick={close}
                  className={({ isActive }) => `context-item ${isActive || current ? 'is-current' : ''}`}
                >
                  {body}
                </NavLink>
              </li>
            );
          })}
          {filtered.length === 0 && (
            <li className="context-empty">
              <span>{items.length === 0 ? emptyNote : '검색 결과가 없습니다.'}</span>
            </li>
          )}
        </ul>

        <Pagination info={info} onPage={setPage} label={`${title} 페이지`} className="pagination--drawer" />

        {footer && <div className="context-panel__foot">{footer}</div>}
        <p className="context-panel__selection">
          현재 선택 <strong>{activeId ?? '—'}</strong>
        </p>
      </aside>
    </>
  );
}
