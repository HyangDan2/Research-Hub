import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { DataContractError, loadDataset, type Dataset } from '../domain/loadData';

export type DataState =
  | { status: 'loading' }
  | { status: 'ready'; dataset: Dataset }
  | { status: 'error'; message: string; file?: string; issues: string[] };

const StateContext = createContext<DataState>({ status: 'loading' });
const DatasetContext = createContext<Dataset | null>(null);

export function DataProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<DataState>({ status: 'loading' });

  useEffect(() => {
    let alive = true;
    loadDataset(import.meta.env.BASE_URL)
      .then((dataset) => {
        if (alive) setState({ status: 'ready', dataset });
      })
      .catch((error: unknown) => {
        if (!alive) return;
        if (error instanceof DataContractError) {
          setState({ status: 'error', message: error.message, file: error.file, issues: error.issues });
        } else {
          setState({ status: 'error', message: error instanceof Error ? error.message : String(error), issues: [] });
        }
      });
    return () => {
      alive = false;
    };
  }, []);

  return (
    <StateContext.Provider value={state}>
      <DatasetContext.Provider value={state.status === 'ready' ? state.dataset : null}>{children}</DatasetContext.Provider>
    </StateContext.Provider>
  );
}

export function useDataState(): DataState {
  return useContext(StateContext);
}

export function useDataset(): Dataset {
  const dataset = useContext(DatasetContext);
  if (!dataset) throw new Error('Dataset is not ready');
  return dataset;
}
