import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';

/**
 * Workspace sub-navigation registry (WO-RH-HF02 WP-01).
 *
 * Each workspace registers its own sub navigation (sections, benchmark views,
 * experiment list …). Desktop renders it inside the one-line context bar; the
 * mobile drawer and the compact bar read the same registration, so there is a
 * single source and no second navigation row.
 */
export interface SubNavItem {
  id: string;
  label: string;
  active?: boolean;
  /** Internal route (hash router path). */
  to?: string;
  onSelect?: () => void;
  disabled?: boolean;
  meta?: string;
}

interface Registry {
  items: SubNavItem[];
  title: string;
  set: (items: SubNavItem[], title: string) => void;
  version: number;
}

const WorkspaceNavContext = createContext<Registry>({ items: [], title: '', set: () => undefined, version: 0 });

function signature(items: SubNavItem[], title: string): string {
  return `${title}|${items.map((item) => `${item.id}:${item.label}:${item.active ? 1 : 0}:${item.to ?? ''}`).join('|')}`;
}

export function WorkspaceNavProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<{ items: SubNavItem[]; title: string; version: number }>({
    items: [],
    title: '',
    version: 0,
  });
  const latest = useRef<SubNavItem[]>([]);

  const set = (items: SubNavItem[], title: string) => {
    latest.current = items;
    setState((previous) => {
      if (signature(previous.items, previous.title) === signature(items, title)) return previous;
      return { items, title, version: previous.version + 1 };
    });
  };

  const value = useMemo<Registry>(
    () => ({ items: state.items, title: state.title, set, version: state.version }),
    [state],
  );
  return <WorkspaceNavContext.Provider value={value}>{children}</WorkspaceNavContext.Provider>;
}

/** Called from a workspace; the registration is stable across re-renders. */
export function useWorkspaceSubNav(items: SubNavItem[], title: string): void {
  const registry = useContext(WorkspaceNavContext);
  const key = signature(items, title);

  useEffect(() => {
    registry.set(items, title);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  useEffect(
    () => () => {
      registry.set([], '');
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );
}

export function useWorkspaceSubNavItems(): { items: SubNavItem[]; title: string } {
  const registry = useContext(WorkspaceNavContext);
  return { items: registry.items, title: registry.title };
}
