import type { DataState } from '../app/DataProvider';

/**
 * Schema failures are shown as an explicit data error (ARCH-03): the hub never
 * fabricates values to fill a broken dataset.
 */
export function DataStateView({ state }: { state: DataState }) {
  if (state.status === 'loading') {
    return (
      <div className="data-state" role="status" aria-live="polite">
        <span className="data-state__spinner" aria-hidden="true" />
        <p className="data-state__title">데이터 계약을 검증하는 중입니다</p>
        <p className="data-state__detail">manifest → research → benchmarks → publications → evidence</p>
      </div>
    );
  }

  if (state.status === 'error') {
    return (
      <div className="data-state data-state--error" role="alert">
        <p className="data-state__eyebrow">Data contract error</p>
        <p className="data-state__title">데이터를 표시할 수 없습니다</p>
        <p className="data-state__detail">
          계약 검증에 실패했습니다. 검증되지 않은 데이터는 수치로 표시하지 않습니다.
        </p>
        <dl className="data-state__files">
          {state.file && (
            <div>
              <dt>파일</dt>
              <dd>{state.file}</dd>
            </div>
          )}
          <div>
            <dt>메시지</dt>
            <dd>{state.message}</dd>
          </div>
        </dl>
        {state.issues.length > 0 && (
          <ul className="data-state__issues">
            {state.issues.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        )}
        <p className="data-state__hint">
          로컬에서 <code>node scripts/validate-data.mjs</code> 를 실행해 전체 계약을 확인할 수 있습니다.
        </p>
      </div>
    );
  }

  return null;
}
