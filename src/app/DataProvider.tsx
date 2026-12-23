import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { loadBoard, loadCatalog } from '../domain/loadData';
import type { BoardDataset } from '../domain/schema';

export type DataState =
  | { status: 'loading' }
  | { status: 'ready'; dataset: BoardDataset }
  | { status: 'error'; message: string };

const DataContext = createContext<DataState>({ status: 'loading' });

export function DataProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<DataState>({ status: 'loading' });

  useEffect(() => {
    let alive = true;
    const baseUrl = import.meta.env.BASE_URL || '/';
    Promise.all([loadBoard(baseUrl), loadCatalog(baseUrl)])
      .then(([board, catalog]) => {
        if (alive) setState({ status: 'ready', dataset: { baseUrl, board, catalog } });
      })
      .catch((error: unknown) => {
        if (alive) setState({ status: 'error', message: error instanceof Error ? error.message : String(error) });
      });
    return () => {
      alive = false;
    };
  }, []);

  return <DataContext.Provider value={state}>{children}</DataContext.Provider>;
}

export function useDataState(): DataState {
  return useContext(DataContext);
}

export function useDataset(): BoardDataset {
  const state = useDataState();
  if (state.status !== 'ready') throw new Error('데이터가 아직 준비되지 않았습니다');
  return state.dataset;
}
