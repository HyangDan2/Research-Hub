import { useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';

/**
 * Sub-view state kept in the URL (`?view=methodology`) so Browser Back/Forward
 * and deep links work inside a workspace, and a reload lands on the same view
 * (FIX-01 "Browser Back / Forward 및 Deep Link 유지").
 */
export function useSubView(views: readonly { id: string }[], fallback: string) {
  const [params, setParams] = useSearchParams();
  const raw = params.get('view');
  const value = raw && views.some((view) => view.id === raw) ? raw : fallback;

  const setValue = useCallback(
    (next: string) => {
      const draft = new URLSearchParams(params);
      draft.set('view', next);
      setParams(draft, { replace: false });
    },
    [params, setParams],
  );

  return [value, setValue] as const;
}
