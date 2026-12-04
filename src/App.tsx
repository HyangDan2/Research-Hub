import { useEffect } from 'react';
import { AppRoutes } from './app/AppRoutes';
import { useDataState } from './app/DataProvider';
import { ensureHd2Theme } from './app/theme';
import { AppHeader } from './components/AppHeader';
import { DataStateView } from './components/DataStateView';
import { StatusBar } from './components/StatusBar';

export default function App() {
  const state = useDataState();

  /* The official runtime is loaded after mount so it docks into the React slot. */
  useEffect(() => {
    void ensureHd2Theme(import.meta.env.BASE_URL);
  }, []);

  const benchmarkStatus =
    state.status === 'ready' ? state.dataset.bundles[0]?.benchmark.status ?? 'pending' : undefined;

  return (
    <div className="app-shell">
      <a className="skip-link" href="#workspace">
        본문으로 건너뛰기
      </a>
      <AppHeader />
      <main className="app-workspace" id="workspace" tabIndex={-1}>
        {state.status === 'ready' ? <AppRoutes /> : <DataStateView state={state} />}
      </main>
      <StatusBar manifest={state.status === 'ready' ? state.dataset.manifest : undefined} benchmarkStatus={benchmarkStatus} />
    </div>
  );
}
