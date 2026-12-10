import { useEffect, useRef, type ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { useDrawers } from '../app/drawers';
import type { SubNavItem } from '../app/workspaceNav';
import { useDialogFocus } from '../lib/useDialog';

/**
 * One-line workspace context bar (WO-RH-HF02 WP-03).
 *
 * Desktop: `[자료 목록] Title   [sub tabs] [Info]`
 * Mobile:  `[자료 목록] Title · SubTab   [Info]`
 *
 * The old hero (large title, long description, eyebrow row, badge stack,
 * oversized action button, separate sub-navigation row) is gone from every
 * workspace except Overview; the detail text lives in the Info sheet.
 */
export function ContextBar({
  title,
  eyebrow,
  subTabs = [],
  subNavLabel = 'Section',
  updated,
  onOpenInfo,
}: {
  title: ReactNode;
  eyebrow?: string;
  subTabs?: SubNavItem[];
  subNavLabel?: string;
  updated?: string;
  onOpenInfo: () => void;
}) {
  const { open, active } = useDrawers();
  const activeTab = subTabs.find((item) => item.active) ?? subTabs[0];

  return (
    <div className="context-bar" data-context-bar>
      <button
        type="button"
        className="context-toggle"
        data-context-open
        onClick={() => open('context')}
        aria-expanded={active === 'context'}
        aria-controls="context-panel"
      >
        <span className="context-toggle__icon" aria-hidden="true" />
        자료 목록
      </button>

      <div className="context-bar__heading">
        {eyebrow && <span className="context-bar__eyebrow">{eyebrow}</span>}
        <h1 className="context-bar__title" title={typeof title === 'string' ? title : undefined}>
          {title}
        </h1>
        {activeTab && (
          <button type="button" className="context-bar__current" onClick={() => open('nav')} aria-label={`${subNavLabel} 이동`}>
            <span aria-hidden="true">·</span> {activeTab.label}
          </button>
        )}
      </div>

      {subTabs.length > 0 && (
        <nav className="context-bar__tabs" aria-label={subNavLabel}>
          {subTabs.map((item) =>
            item.to && !item.onSelect ? (
              <NavLink
                key={item.id}
                to={item.to}
                className={`context-bar__tab ${item.active ? 'is-current' : ''}`}
                aria-current={item.active ? 'page' : undefined}
              >
                {item.label}
              </NavLink>
            ) : (
              <button
                key={item.id}
                type="button"
                className={`context-bar__tab ${item.active ? 'is-current' : ''}`}
                aria-pressed={Boolean(item.active)}
                disabled={item.disabled}
                onClick={item.onSelect}
              >
                {item.label}
              </button>
            ),
          )}
        </nav>
      )}

      <div className="context-bar__right">
        {updated && <span className="context-bar__updated">Updated {updated}</span>}
        <button type="button" className="context-bar__info" data-info-open onClick={onOpenInfo} aria-haspopup="dialog">
          Info
        </button>
      </div>
    </div>
  );
}

/** Info sheet: the detail the compact bar no longer carries. */
export function InfoSheet({
  open,
  onClose,
  title,
  eyebrow,
  badges,
  description,
  meta,
  extra,
  actions,
}: {
  open: boolean;
  onClose: () => void;
  title: ReactNode;
  eyebrow?: string;
  badges?: ReactNode;
  description?: ReactNode;
  meta?: Array<{ key: string; value: ReactNode }>;
  extra?: ReactNode;
  actions?: ReactNode;
}) {
  const panelRef = useRef<HTMLDivElement>(null);
  useDialogFocus(open, panelRef, onClose);

  useEffect(() => {
    if (!open) return undefined;
    return () => undefined;
  }, [open]);

  return (
    <>
      <button
        type="button"
        className={`info-scrim ${open ? 'is-open' : ''}`}
        tabIndex={-1}
        aria-hidden={open ? undefined : 'true'}
        aria-label="정보 닫기"
        onClick={onClose}
      />
      <div
        className={`info-sheet ${open ? 'is-open' : ''}`}
        role="dialog"
        aria-modal={open ? 'true' : undefined}
        aria-label="Workspace 정보"
        aria-hidden={open ? undefined : 'true'}
        ref={panelRef}
        data-info-sheet
      >
        <header className="info-sheet__head">
          {eyebrow && <p className="info-sheet__eyebrow">{eyebrow}</p>}
          <h2>{title}</h2>
          <button type="button" className="info-sheet__close" onClick={onClose} aria-label="정보 닫기" data-autofocus>
            <span aria-hidden="true">×</span>
          </button>
        </header>
        <div className="info-sheet__body">
          {badges && <div className="info-sheet__badges">{badges}</div>}
          {description && <p className="info-sheet__desc">{description}</p>}
          {meta && meta.length > 0 && (
            <dl className="info-sheet__meta">
              {meta.map((item) => (
                <div key={item.key}>
                  <dt>{item.key}</dt>
                  <dd>{item.value}</dd>
                </div>
              ))}
            </dl>
          )}
          {extra}
          {actions && <div className="info-sheet__actions">{actions}</div>}
        </div>
      </div>
    </>
  );
}
