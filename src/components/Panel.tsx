import type { ReactNode } from 'react';

export type Tone = 'neutral' | 'accent' | 'ok' | 'warn' | 'danger';

export function Badge({ tone = 'neutral', children, title }: { tone?: Tone; children: ReactNode; title?: string }) {
  return (
    <span className={`badge badge--${tone}`} title={title}>
      {children}
    </span>
  );
}

export function Panel({
  title,
  eyebrow,
  actions,
  children,
  footer,
  className = '',
  bodyClassName = '',
  scroll = false,
  ...rest
}: {
  title?: ReactNode;
  eyebrow?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
  className?: string;
  bodyClassName?: string;
  scroll?: boolean;
} & { 'aria-label'?: string; id?: string }) {
  return (
    <section className={`panel ${className}`} {...rest}>
      {(title || actions || eyebrow) && (
        <header className="panel__head">
          <div className="panel__titles">
            {eyebrow && <p className="panel__eyebrow">{eyebrow}</p>}
            {title && <h2 className="panel__title">{title}</h2>}
          </div>
          {actions && <div className="panel__actions">{actions}</div>}
        </header>
      )}
      <div className={`panel__body ${scroll ? 'is-scroll' : ''} ${bodyClassName}`}>{children}</div>
      {footer && <footer className="panel__foot">{footer}</footer>}
    </section>
  );
}

export function EmptyState({
  title,
  detail,
  hint,
  compact = false,
}: {
  title: string;
  detail?: string;
  hint?: string;
  compact?: boolean;
}) {
  return (
    <div className={`empty ${compact ? 'empty--compact' : ''}`} role="note">
      <span className="empty__glyph" aria-hidden="true" />
      <p className="empty__title">{title}</p>
      {detail && <p className="empty__detail">{detail}</p>}
      {hint && <p className="empty__hint">{hint}</p>}
    </div>
  );
}

export function KeyValueList({
  items,
  columns = 1,
}: {
  items: Array<{ key: string; value: ReactNode; note?: string }>;
  columns?: 1 | 2;
}) {
  return (
    <dl className={`kv kv--${columns}`}>
      {items.map((item) => (
        <div className="kv__row" key={item.key}>
          <dt>{item.key}</dt>
          <dd>
            <span className="kv__value">{item.value}</span>
            {item.note && <span className="kv__note">{item.note}</span>}
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function KpiCard({ label, value, note, tone = 'neutral' }: { label: string; value: ReactNode; note?: string; tone?: Tone }) {
  return (
    <div className={`kpi kpi--${tone}`}>
      <p className="kpi__label">{label}</p>
      <p className="kpi__value">{value}</p>
      {note && <p className="kpi__note">{note}</p>}
    </div>
  );
}

export function SectionTitle({ children, meta }: { children: ReactNode; meta?: ReactNode }) {
  return (
    <div className="section-title">
      <h3>{children}</h3>
      {meta && <span>{meta}</span>}
    </div>
  );
}

/** A measured value is a number; anything else is shown as N/A or Pending. */
export function Measurement({ value, pending = 'N/A', unit }: { value: number | null; pending?: string; unit?: string }) {
  if (value === null) {
    return <span className="measurement measurement--missing">{pending}</span>;
  }
  return (
    <span className="measurement">
      {value}
      {unit ? <span className="measurement__unit">{unit}</span> : null}
    </span>
  );
}
