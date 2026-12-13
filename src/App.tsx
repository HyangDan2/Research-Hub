import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { AppRoutes } from './app/AppRoutes';
import { useDataState } from './app/DataProvider';
import { DrawerProvider } from './app/drawers';
import { ensureHd2Theme } from './app/theme';
import { WorkspaceNavProvider } from './app/workspaceNav';
import { AppHeader } from './components/AppHeader';
import { DataStateView } from './components/DataStateView';
import { StatusBar } from './components/StatusBar';

export default function App() {
  const state = useDataState();

  /* The official runtime is loaded after mount so it docks into the React slot. */
  useEffect(() => {
    void ensureHd2Theme(import.meta.env.BASE_URL);
  }, []);

  /* The status bar reports the track on screen. Deep links carry the track id
     (/benchmarks/R-004); a workspace that merges tracks may not claim one status. */
  const location = useLocation();
  const benchmarkStatus = (() => {
    if (location.pathname === '/mission' || state.status !== 'ready') return undefined;
    const { bundles, bundleById } = state.dataset;
    const scoped = bundleById.get(location.pathname.split('/')[2] ?? '');
    if (scoped) return scoped.benchmark.status;
    const statuses = new Set(bundles.map((entry) => entry.benchmark.status));
    return statuses.size > 1 ? 'mixed' : bundles[0]?.benchmark.status ?? 'pending';
  })();

  return (
    <DrawerProvider>
      <WorkspaceNavProvider>
        <div className="app-shell">
          <a className="skip-link" href="#workspace">
            본문으로 건너뛰기
          </a>
          <AppHeader />
          <main className="app-workspace" id="workspace" tabIndex={-1}>
            {state.status === 'ready' || location.pathname === '/mission' ? <AppRoutes /> : <DataStateView state={state} />}
          </main>
          <StatusBar manifest={state.status === 'ready' ? state.dataset.manifest : undefined} benchmarkStatus={benchmarkStatus} />
        </div>
      </WorkspaceNavProvider>
    </DrawerProvider>
  );
}
