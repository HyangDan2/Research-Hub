import { useEffect } from 'react';
import { AppRoutes } from './app/AppRoutes';
import { useDataState } from './app/DataProvider';
import { ensureHd2Theme } from './app/theme';
import { AppHeader } from './components/AppHeader';
import { DataStateView } from './components/DataStateView';
import { StatusBar } from './components/StatusBar';

export default function App() {
  const state = useDataState();

  /* The official runtimes are loaded after mount so they dock into the React
     slots instead of falling back to their floating positions. */
  useEffect(() => {
    void ensureHd2Theme(import.meta.env.BASE_URL);

    /* `hd2-share.js` (unmodified HD2Lab contract) binds `#share-toggle` by id on
       load. The same button is moved from the document body into the header
       utility slot, which is how Research Hub drops the floating corner button
       without touching the shared script or its CSS. */
    const slot = document.querySelector('[data-share-slot]');
    const button = document.getElementById('share-toggle');
    if (slot && button && button.parentElement !== slot) slot.appendChild(button);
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
