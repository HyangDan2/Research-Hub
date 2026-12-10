import { useEffect, useMemo, useState } from 'react';
import { useDataset } from '../app/DataProvider';
import { loadText } from '../domain/loadData';
import { renderMarkdownDocument, type OutlineItem } from '../lib/markdown';

type MarkdownState =
  | { status: 'loading' }
  | { status: 'ready'; html: string; headings: OutlineItem[]; frontmatter: Record<string, string | string[]> | null }
  | { status: 'error'; message: string };

/**
 * Fetches a report file and renders it as sanitized Markdown + KaTeX (WS-04),
 * with the same document contract the HD2Markdown Viewer uses: frontmatter card,
 * heading ids that feed the TOC, and relative images resolved from the file.
 */
export function MarkdownView({
  relativePath,
  className = '',
  onOutline,
  idPrefix = '',
}: {
  relativePath: string;
  className?: string;
  onOutline?: (headings: OutlineItem[]) => void;
  idPrefix?: string;
}) {
  const dataset = useDataset();
  const [state, setState] = useState<MarkdownState>({ status: 'loading' });

  useEffect(() => {
    let alive = true;
    setState({ status: 'loading' });
    loadText(dataset.baseUrl, relativePath)
      .then((source) => {
        if (!alive) return;
        const rendered = renderMarkdownDocument(source, { docPath: relativePath });
        setState({ status: 'ready', ...rendered });
        onOutline?.(rendered.headings);
      })
      .catch((error: unknown) => {
        if (!alive) return;
        setState({ status: 'error', message: error instanceof Error ? error.message : String(error) });
      });
    return () => {
      alive = false;
    };
    // onOutline is a reporting callback; re-fetching on its identity would loop.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataset.baseUrl, relativePath]);

  const html = useMemo(() => (state.status === 'ready' ? state.html : ''), [state]);

  if (state.status === 'loading') {
    return (
      <p className="markdown-loading" role="status">
        문서를 불러오는 중입니다…
      </p>
    );
  }
  if (state.status === 'error') {
    return (
      <p className="markdown-error" role="alert">
        문서를 표시할 수 없습니다 — {state.message}
      </p>
    );
  }

  return (
    <div className={`markdown-shell ${className}`.trim()} id={idPrefix ? `${idPrefix}-document` : undefined}>
      {state.frontmatter && (
        <details className="frontmatter-card">
          <summary>문서 정보 (frontmatter)</summary>
          <dl>
            {Object.entries(state.frontmatter).map(([key, value]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{Array.isArray(value) ? value.join(', ') : value}</dd>
              </div>
            ))}
          </dl>
        </details>
      )}
      <div className="markdown" dangerouslySetInnerHTML={{ __html: html }} />
    </div>
  );
}
