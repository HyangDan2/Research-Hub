import { Navigate, Route, Routes } from 'react-router-dom';
import { ProgressBoard } from '../workspaces/board/ProgressBoard';
import { DocsWorkspace } from '../workspaces/docs/DocsWorkspace';

function NotFound() {
  return (
    <div className="not-found">
      <p className="eyebrow">404</p>
      <h1>페이지를 찾을 수 없습니다</h1>
      <p>요청한 주소에 해당하는 화면이 없습니다.</p>
      <a className="button button-primary" href="#/">
        진행현황판으로 이동
      </a>
    </div>
  );
}

/**
 * Hash routes survive a static subpath host (GitHub Pages /Research-Hub/)
 * and a reload without server rewrites.
 */
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<ProgressBoard />} />
      <Route path="/docs" element={<Navigate to="/docs/overview" replace />} />
      <Route path="/docs/:docId" element={<DocsWorkspace />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
