import { useState, type ReactNode } from 'react';
import { NavLink } from 'react-router-dom';

export interface ContextItem {
  id: string;
  label: string;
  meta?: ReactNode;
  to?: string;
  badge?: ReactNode;
  disabled?: boolean;
}

/**
 * Left context panel for master-detail workspaces (UI-03). Below 930px it
 * becomes a drawer opened by the "목록" button, so every item stays reachable.
 */
export function ContextPanel({
  title,
  items,
  footer,
  onSelect,
  activeId,
}: {
  title: string;
  items: ContextItem[];
  footer?: ReactNode;
  onSelect?: (id: string) => void;
  activeId?: string;
}) {
  const [open, setOpen] = useState(false);

  const close = () => setOpen(false);

  return (
    <>
      <button
        type="button"
        className="context-toggle"
        onClick={() => setOpen(true)}
        aria-expanded={open}
        aria-controls="context-panel"
      >
        <span className="context-toggle__icon" aria-hidden="true" />
        {title}
      </button>
      <button
        type="button"
        className={`context-scrim ${open ? 'is-open' : ''}`}
        tabIndex={-1}
        aria-label="목록 닫기"
        onClick={close}
      />
      <aside className={`context-panel ${open ? 'is-open' : ''}`} id="context-panel" aria-label={title}>
        <header className="context-panel__head">
          <h2>{title}</h2>
          <button type="button" className="context-close" onClick={close} aria-label="목록 닫기">
            <span aria-hidden="true">×</span>
          </button>
        </header>
        <ul className="context-list">
          {items.map((item) => {
            const active = activeId ? item.id === activeId : false;
            const body = (
              <>
                <span className="context-item__id">{item.id}</span>
                <span className="context-item__label">{item.label}</span>
                {item.meta && <span className="context-item__meta">{item.meta}</span>}
                {item.badge && <span className="context-item__badge">{item.badge}</span>}
              </>
            );

            if (item.disabled) {
              return (
                <li key={item.id}>
                  <span className="context-item is-disabled" aria-disabled="true">
                    {body}
                  </span>
                </li>
              );
            }

            if (onSelect) {
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    className={`context-item ${active ? 'is-current' : ''}`}
                    onClick={() => {
                      onSelect(item.id);
                      close();
                    }}
                    aria-pressed={active}
                  >
                    {body}
                  </button>
                </li>
              );
            }

            return (
              <li key={item.id}>
                <NavLink
                  to={item.to ?? '#'}
                  onClick={close}
                  className={({ isActive }) => `context-item ${isActive ? 'is-current' : ''}`}
                >
                  {body}
                </NavLink>
              </li>
            );
          })}
        </ul>
        {footer && <div className="context-panel__foot">{footer}</div>}
      </aside>
    </>
  );
}
