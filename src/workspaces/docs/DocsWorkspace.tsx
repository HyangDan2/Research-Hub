import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { docPath } from '../../app/navigation';
import { formatDay } from '../../domain/format';
import { loadDocText } from '../../domain/loadData';
import type { DocMeta } from '../../domain/schema';
import { useDialogFocus } from '../../lib/useDialog';
import { renderMarkdownDocument, type OutlineItem } from '../../lib/markdown';

type DocState =
  | { status: 'loading' }
  | { status: 'ready'; html: string; headings: OutlineItem[]; chars: number }
  | { status: 'error'; message: string };

function escapeId(id: string): string {
  return typeof CSS !== 'undefined' && typeof CSS.escape === 'function' ? CSS.escape(id) : id.replace(/["\\]/g, '\\$&');
}

async function copyText(value: string): Promise<boolean> {
  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(value);
      return true;
    }
  } catch {
    /* fall through to the legacy path */
  }
  try {
    const area = document.createElement('textarea');
    area.value = value;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand('copy');
    area.remove();
    return ok;
  } catch {
    return false;
  }
}

/**
 * 문서함 (`/docs/:docId`): Eleventy / PKPilot0008-style Markdown reader.
 *
 * Desktop: grouped document sidebar | full-width article | on-page TOC.
 * Below 1280px the sidebar and TOC move into a left drawer opened from the doc
 * bar, so the raw TOC never pushes the article down on a phone.
 */
export function DocsWorkspace() {
  const { docId } = useParams();
  const { baseUrl, catalog } = useDataset();
  const docs = catalog.docs;
  const activeDoc = useMemo(() => docs.find((doc) => doc.id === docId), [docs, docId]);
  const activeIndex = activeDoc ? docs.indexOf(activeDoc) : -1;
  const activeGroup = activeDoc ? catalog.groups.find((group) => group.id === activeDoc.groupId) : undefined;

  const [state, setState] = useState<DocState>({ status: 'loading' });
  const [drawerOpen, setDrawerOpen] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const markdownRef = useRef<HTMLDivElement>(null);
  const drawerPanelRef = useRef<HTMLDivElement>(null);

  useDialogFocus(drawerOpen, drawerPanelRef, () => setDrawerOpen(false));

  useEffect(() => {
    setDrawerOpen(false);
  }, [docId]);

  useEffect(() => {
    if (!activeDoc) return;
    let alive = true;
    setState({ status: 'loading' });
    loadDocText(baseUrl, activeDoc.file)
      .then((source) => {
        if (!alive) return;
        const rendered = renderMarkdownDocument(source, { docPath: `docs/${activeDoc.file}` });
        /* The document title is rendered once in .doc-head; drop the duplicate
           leading Markdown # title from the body. */
        const html = rendered.html.replace(/^\s*<h1[^>]*>[\s\S]*?<\/h1>\s*/, '');
        setState({ status: 'ready', html, headings: rendered.headings, chars: source.length });
        scrollRef.current?.scrollTo({ top: 0 });
      })
      .catch((error: unknown) => {
        if (alive) setState({ status: 'error', message: error instanceof Error ? error.message : String(error) });
      });
    return () => {
      alive = false;
    };
  }, [baseUrl, activeDoc]);

  const scrollToHeading = useCallback((id: string) => {
    const element = markdownRef.current?.querySelector(`[id="${escapeId(id)}"]`);
    element?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setDrawerOpen(false);
  }, []);

  const onArticleClick = useCallback((event: React.MouseEvent<HTMLDivElement>) => {
    const target = event.target as HTMLElement | null;
    const button = target?.closest<HTMLButtonElement>('.md-copy');
    if (!button) return;
    const code = button.closest('.md-code')?.querySelector('code');
    if (!code) return;
    void copyText(code.textContent ?? '').then((ok) => {
      if (!ok) return;
      button.textContent = '복사됨';
      button.classList.add('is-done');
      window.setTimeout(() => {
        button.textContent = '복사';
        button.classList.remove('is-done');
      }, 1600);
    });
  }, []);

  const headings = state.status === 'ready' ? state.headings : [];
  const groupDocs = (groupId: string) => docs.filter((doc) => doc.groupId === groupId);
  const prevDoc = activeIndex > 0 ? docs[activeIndex - 1] : undefined;
  const nextDoc = activeIndex >= 0 && activeIndex < docs.length - 1 ? docs[activeIndex + 1] : undefined;

  const docList = (
    <nav className="docs-nav" aria-label="문서 목록">
      {catalog.groups.map((group) => {
        const items = groupDocs(group.id);
        if (items.length === 0) return null;
        return (
          <section key={group.id} className="docs-nav__group">
            <h3>{group.label}</h3>
            <ul>
              {items.map((doc: DocMeta) => (
                <li key={doc.id}>
                  <Link
                    to={docPath(doc.id)}
                    onClick={() => setDrawerOpen(false)}
                    className={`docs-nav__link${doc.id === docId ? ' is-active' : ''}`}
                    aria-current={doc.id === docId ? 'page' : undefined}
                  >
                    {doc.title}
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </nav>
  );

  const tocList =
    headings.length > 0 ? (
      <nav className="toc-nav" aria-label="이 문서의 목차">
        {headings
          .filter((heading) => heading.level >= 2 && heading.level <= 3)
          .map((heading) => (
            <button
              key={heading.id}
              type="button"
              className="toc-link"
              data-level={heading.level}
              data-heading-id={heading.id}
              onClick={() => scrollToHeading(heading.id)}
            >
              {heading.text}
            </button>
          ))}
      </nav>
    ) : (
      <p className="toc-empty">제목이 있는 문서를 열면 목차가 나타납니다.</p>
    );

  if (!activeDoc) {
    return (
      <div className="docs-view docs-view--missing">
        <div className="docs-missing">
          <p className="eyebrow">Documents</p>
          <h1>문서를 찾을 수 없습니다</h1>
          <p>요청한 주소의 문서가 문서함에 없습니다.</p>
          <Link className="button button-primary" to="/docs/overview">
            문서함 첫 문서 열기
          </Link>
        </div>
      </div>
    );
  }

  const drawer = (
    <div id="docs-drawer" className={`docs-drawer ${drawerOpen ? 'is-open' : ''}`} aria-hidden={drawerOpen ? undefined : 'true'}>
      <button className="drawer__backdrop" type="button" tabIndex={-1} aria-label="문서 목록 닫기" onClick={() => setDrawerOpen(false)} />
      <div className="docs-drawer__panel" ref={drawerPanelRef} role="dialog" aria-modal="true" aria-label="문서 목록과 목차">
        <div className="drawer__head">
          <span className="drawer__brand">
            <strong>문서함</strong>
          </span>
          <button className="drawer__close" type="button" onClick={() => setDrawerOpen(false)} aria-label="문서 목록 닫기" data-autofocus>
            <span aria-hidden="true">×</span>
          </button>
        </div>
        <div className="drawer__scroll">
          <p className="drawer__group-title">문서 목록</p>
          {docList}
          <div className="docs-drawer__toc">
            <p className="drawer__group-title">이 문서의 목차</p>
            {tocList}
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <div className="docs-view">
      <aside className="docs-side" aria-label="문서함">
        <div className="docs-side__head">
          <p className="eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            Documents
          </p>
          <h2>문서함</h2>
          <p className="docs-side__count">문서 {docs.length}편 · {catalog.groups.length}개 분류</p>
        </div>
        <div className="docs-side__scroll">{docList}</div>
      </aside>

      <section className="docs-main" aria-label="문서 뷰어">
        <div className="doc-bar">
          <div className="doc-bar__left">
            <button
              type="button"
              className="doc-bar__menu"
              aria-expanded={drawerOpen}
              aria-controls="docs-drawer"
              onClick={() => setDrawerOpen(true)}
            >
              <svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" aria-hidden="true" focusable="false">
                <path d="M7.4 5.6h8.4M7.4 10h8.4M7.4 14.4h8.4" />
                <path d="M4.2 5.6h.02M4.2 10h.02M4.2 14.4h.02" />
              </svg>
              <span className="doc-bar__menu-label-long">문서 목록</span>
              <span className="doc-bar__menu-label-short">목차</span>
            </button>
            <span className="doc-bar__group">{activeGroup?.label ?? '문서'}</span>
            <span className="doc-bar__title">{activeDoc.title}</span>
          </div>
          <div className="doc-bar__right">
            <span className="doc-bar__meta">갱신 {formatDay(activeDoc.updatedAt)}</span>
            {state.status === 'ready' && (
              <span className="doc-bar__meta">약 {Math.max(1, Math.round(state.chars / 500))}분</span>
            )}
          </div>
        </div>

        <div className="doc-body">
          <div className="doc-scroll" ref={scrollRef}>
            <div className="doc-inner">
              <header className="doc-head">
                <p className="doc-eyebrow">{activeGroup?.label ?? '문서'}</p>
                <h1 className="doc-title">{activeDoc.title}</h1>
                <p className="doc-summary">{activeDoc.summary}</p>
                <div className="doc-tags">
                  {activeDoc.tags.map((tag) => (
                    <span key={tag} className="doc-tag">
                      {tag}
                    </span>
                  ))}
                  <span className="doc-tag doc-tag--date">갱신 {formatDay(activeDoc.updatedAt)}</span>
                </div>
              </header>

              {state.status === 'loading' && (
                <p className="markdown-loading" role="status">
                  문서를 불러오는 중입니다…
                </p>
              )}
              {state.status === 'error' && (
                <p className="markdown-error" role="alert">
                  문서를 표시할 수 없습니다 — {state.message}
                </p>
              )}
              {state.status === 'ready' && (
                <div
                  className="markdown-body"
                  ref={markdownRef}
                  onClick={onArticleClick}
                  dangerouslySetInnerHTML={{ __html: state.html }}
                />
              )}

              <footer className="doc-foot">
                <div className="doc-foot__nav">
                  {prevDoc ? (
                    <Link className="doc-step-link" to={docPath(prevDoc.id)} data-direction="prev">
                      <span aria-hidden="true">←</span>
                      <span>
                        <small>이전 문서</small>
                        <strong>{prevDoc.title}</strong>
                      </span>
                    </Link>
                  ) : (
                    <span />
                  )}
                  {nextDoc && (
                    <Link className="doc-step-link" to={docPath(nextDoc.id)} data-direction="next">
                      <span>
                        <small>다음 문서</small>
                        <strong>{nextDoc.title}</strong>
                      </span>
                      <span aria-hidden="true">→</span>
                    </Link>
                  )}
                </div>
                <div className="doc-end">
                  <span className="doc-end__mark">END OF DOCUMENT</span>
                  <Link className="text-link" to="/">
                    ← 진행현황판으로 돌아가기
                  </Link>
                </div>
              </footer>
            </div>
          </div>

          <aside className="doc-toc" aria-label="목차">
            <p className="doc-toc__title">목차</p>
            {tocList}
          </aside>
        </div>
      </section>

      {createPortal(drawer, document.body)}
    </div>
  );
}
