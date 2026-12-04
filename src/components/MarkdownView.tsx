import { useEffect, useMemo, useState } from 'react';
import { useDataset } from '../app/DataProvider';
import { loadText } from '../domain/loadData';
import { renderMarkdown } from '../lib/markdown';

type MarkdownState = { status: 'loading' } | { status: 'ready'; html: string } | { status: 'error'; message: string };

/** Fetches a report file and renders it as sanitized Markdown + KaTeX (WS-04). */
export function MarkdownView({ relativePath, className = '' }: { relativePath: string; className?: string }) {
  const dataset = useDataset();
  const [state, setState] = useState<MarkdownState>({ status: 'loading' });

  useEffect(() => {
    let alive = true;
    setState({ status: 'loading' });
    loadText(dataset.baseUrl, relativePath)
      .then((source) => {
        if (!alive) return;
        setState({ status: 'ready', html: renderMarkdown(source) });
      })
      .catch((error: unknown) => {
        if (!alive) return;
        setState({ status: 'error', message: error instanceof Error ? error.message : String(error) });
      });
    return () => {
      alive = false;
    };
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

  return <div className={`markdown ${className}`} dangerouslySetInnerHTML={{ __html: html }} />;
}
