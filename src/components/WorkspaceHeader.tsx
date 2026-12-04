import type { ReactNode } from 'react';

export function WorkspaceHeader({
  eyebrow,
  title,
  description,
  badges,
  actions,
  children,
}: {
  eyebrow?: string;
  title: ReactNode;
  description?: ReactNode;
  badges?: ReactNode;
  actions?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <header className="detail-head">
      <div className="detail-head__main">
        {eyebrow && <p className="detail-head__eyebrow">{eyebrow}</p>}
        <h1 className="detail-head__title">{title}</h1>
        {description && <p className="detail-head__desc">{description}</p>}
        {badges && <div className="detail-head__badges">{badges}</div>}
      </div>
      {actions && <div className="detail-head__actions">{actions}</div>}
      {children}
    </header>
  );
}
