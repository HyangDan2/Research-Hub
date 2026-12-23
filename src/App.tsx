import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { AppRoutes } from './app/AppRoutes';
import { useDataState } from './app/DataProvider';
import { ensureHd2Theme } from './app/theme';
import { AppHeader } from './components/AppHeader';
import { StatusBar } from './components/StatusBar';

export default function App() {
  const state = useDataState();
  const location = useLocation();

  /* The official runtime is loaded after mount so it docks into the React slot. */
  useEffect(() => {
    void ensureHd2Theme(import.meta.env.BASE_URL);
  }, []);

  const view = location.pathname.startsWith('/docs') ? '문서함' : '진행현황판';

  return (
    <div className="app-shell">
      <a className="skip-link" href="#workspace">
        본문으로 건너뛰기
      </a>
      <AppHeader />
      <main className="app-workspace" id="workspace" tabIndex={-1}>
        {state.status === 'loading' && (
          <div className="data-state" role="status">
            <p>현황 데이터를 불러오는 중입니다…</p>
          </div>
        )}
        {state.status === 'error' && (
          <div className="data-state data-state--error" role="alert">
            <h1>현황 데이터를 불러오지 못했습니다</h1>
            <p>{state.message}</p>
          </div>
        )}
        {state.status === 'ready' && <AppRoutes />}
      </main>
      <StatusBar site={state.status === 'ready' ? state.dataset.board.site : undefined} view={view} />
    </div>
  );
}
