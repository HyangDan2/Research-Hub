import { useEffect, useMemo, useRef, useState } from 'react';
import { useDataset } from '../app/DataProvider';
import { loadText } from '../domain/loadData';
import { renderMarkdown } from '../lib/markdown';

type MarkdownState = { status: 'loading' } | { status: 'ready'; html: string } | { status: 'error'; message: string };

export interface Heading {
  id: string;
  text: string;
  level: 2 | 3;
}

/** Fetches a report file and renders it as sanitized Markdown + KaTeX (WS-04). */
export function MarkdownView({
  relativePath,
  className = '',
  onHeadings,
}: {
  relativePath: string;
  className?: string;
  onHeadings?: (headings: Heading[]) => void;
}) {
  const dataset = useDataset();
  const [state, setState] = useState<MarkdownState>({ status: 'loading' });
  const rootRef = useRef<HTMLDivElement>(null);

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

  /* Give every h2/h3 a stable anchor and report the outline to the reader TOC. */
  useEffect(() => {
    if (state.status !== 'ready' || !onHeadings) return;
    const root = rootRef.current;
    if (!root) return;
    const nodes = [...root.querySelectorAll<HTMLHeadingElement>('h2, h3')];
    const outline = nodes.map((node, index) => {
      if (!node.id) node.id = `doc-section-${index + 1}`;
      return { id: node.id, text: node.textContent ?? '', level: node.tagName === 'H2' ? 2 : 3 } as Heading;
    });
    onHeadings(outline);
  }, [state, onHeadings]);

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

  return <div className={`markdown ${className}`} ref={rootRef} dangerouslySetInnerHTML={{ __html: html }} />;
}
