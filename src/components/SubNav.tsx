import type { ReactNode } from 'react';

export interface SubView {
  id: string;
  label: string;
}

/**
 * Compact sub navigation inside a workspace (FIX-05). Tabs while there is room;
 * on phones the same items become a native selector so no item can ever be cut
 * off the screen edge (a scroll-and-hope tab strip is exactly what the work
 * order forbids).
 */
export function SubNav({
  items,
  value,
  onChange,
  label,
  trailing,
}: {
  items: readonly SubView[];
  value: string;
  onChange: (id: string) => void;
  label: string;
  trailing?: ReactNode;
}) {
  return (
    <div className="subnav-row" data-region="sub-nav">
      <nav className="subnav" aria-label={label}>
        {items.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`subnav__item ${value === item.id ? 'is-current' : ''}`}
            aria-pressed={value === item.id}
            onClick={() => onChange(item.id)}
          >
            {item.label}
          </button>
        ))}
      </nav>

      <label className="subnav-select">
        <span className="visually-hidden">{label}</span>
        <select value={value} onChange={(event) => onChange(event.target.value)} aria-label={label}>
          {items.map((item) => (
            <option key={item.id} value={item.id}>
              {item.label}
            </option>
          ))}
        </select>
        <span className="subnav-select__chevron" aria-hidden="true">
          ⌄
        </span>
      </label>

      {trailing && <div className="subnav-row__trailing">{trailing}</div>}
    </div>
  );
}
