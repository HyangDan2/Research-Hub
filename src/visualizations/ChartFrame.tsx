import type { ReactNode } from 'react';

export function ChartFrame({
  title,
  description,
  actions,
  children,
  footnote,
  className = '',
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
  footnote?: ReactNode;
  className?: string;
}) {
  return (
    <section className={`chart-frame ${className}`} aria-label={title}>
      <header className="chart-frame__head">
        <h3>{title}</h3>
        {actions}
      </header>
      {description && <p className="chart-frame__desc">{description}</p>}
      <div className="chart-frame__plot">{children}</div>
      {footnote && <p className="chart-frame__foot">{footnote}</p>}
    </section>
  );
}

export function PendingOverlay({ label = 'Benchmark Pending' }: { label?: string }) {
  return (
    <div className="chart-pending" role="note">
      <span className="chart-pending__dot" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}
