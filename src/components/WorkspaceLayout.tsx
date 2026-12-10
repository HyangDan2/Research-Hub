import { useState, type ReactNode } from 'react';
import type { SubNavItem } from '../app/workspaceNav';
import { ContextBar, InfoSheet } from './ContextBar';
import { ContextPanel, type ContextItem } from './ContextPanel';

export interface WorkspaceListSpec {
  title: string;
  items: ContextItem[];
  collection: string;
  footer?: ReactNode;
  searchable?: boolean;
  onSelect?: (id: string) => void;
  activeId?: string;
  emptyNote?: string;
}

/**
 * Shared frame for the five document workspaces (WP-01/02/03/08):
 * a single-line context bar, the overlay list drawer and the Info sheet around
 * a full-width main workspace. Overview keeps its own hero and does not use it.
 */
export function WorkspaceLayout({
  list,
  classification,
  title,
  eyebrow,
  subTabs,
  subNavLabel,
  updated,
  badges,
  description,
  meta,
  infoExtra,
  actions,
  className = '',
  children,
}: {
  list: WorkspaceListSpec;
  /** e.g. `R-004 · Research project` — the detail the hero used to shout. */
  classification?: string;
  title: ReactNode;
  eyebrow?: string;
  subTabs?: SubNavItem[];
  subNavLabel?: string;
  updated?: string;
  badges?: ReactNode;
  description?: ReactNode;
  meta?: Array<{ key: string; value: ReactNode }>;
  infoExtra?: ReactNode;
  actions?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  const [infoOpen, setInfoOpen] = useState(false);

  return (
    <div className={`workspace workspace--focus ${className}`.trim()} data-main>
      <ContextBar
        title={title}
        eyebrow={eyebrow}
        subTabs={subTabs}
        subNavLabel={subNavLabel}
        updated={updated}
        onOpenInfo={() => setInfoOpen(true)}
      />

      <InfoSheet
        open={infoOpen}
        onClose={() => setInfoOpen(false)}
        title={title}
        eyebrow={classification ?? eyebrow}
        badges={badges}
        description={description}
        meta={meta}
        extra={infoExtra}
        actions={actions}
      />

      <div className="workspace-main">
        {children}
      </div>

      <ContextPanel
        title={list.title}
        items={list.items}
        footer={list.footer}
        searchable={list.searchable}
        onSelect={list.onSelect}
        activeId={list.activeId}
        collection={list.collection}
        emptyNote={list.emptyNote}
      />
    </div>
  );
}
