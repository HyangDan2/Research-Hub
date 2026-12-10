import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';

/**
 * One overlay at a time (WO-RH-HF02 WP-02).
 *
 * The left drawer selects a document/research item; the right drawer is the
 * global navigation. Opening either closes the other, so a phone never shows
 * two drawers stacked and a desktop never hides the workspace twice over.
 */
export type DrawerName = 'context' | 'nav' | null;

interface DrawerState {
  active: DrawerName;
  open: (name: Exclude<DrawerName, null>) => void;
  close: () => void;
}

const DrawerContext = createContext<DrawerState>({ active: null, open: () => undefined, close: () => undefined });

export function DrawerProvider({ children }: { children: ReactNode }) {
  const [active, setActive] = useState<DrawerName>(null);
  const open = useCallback((name: Exclude<DrawerName, null>) => setActive(name), []);
  const close = useCallback(() => setActive(null), []);
  const value = useMemo(() => ({ active, open, close }), [active, open, close]);
  return <DrawerContext.Provider value={value}>{children}</DrawerContext.Provider>;
}

export function useDrawers(): DrawerState {
  return useContext(DrawerContext);
}
