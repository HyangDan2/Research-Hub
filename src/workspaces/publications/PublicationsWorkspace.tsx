import { useMemo, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { useWorkspaceSubNav } from '../../app/workspaceNav';
import { MarkdownView } from '../../components/MarkdownView';
import { Badge, EmptyState, KeyValueList, Panel } from '../../components/Panel';
import { WorkspaceLayout } from '../../components/WorkspaceLayout';
import { formatDate } from '../../domain/format';
import { dataUrl, researchFilePath } from '../../domain/loadData';
import { updatedLabel } from '../../lib/collection';
import type { OutlineItem } from '../../lib/markdown';

const typeTone = {
  'technical-report': 'ok',
  protocol: 'accent',
  policy: 'neutral',
  dataset: 'warn',
} as const;

const VIEWER_URL = 'https://hyangdan2.github.io/PKPilot0008/';

export function PublicationsWorkspace() {
  const dataset = useDataset();
  const { publicationId } = useParams();
  const [outline, setOutline] = useState<OutlineItem[]>([]);
  const readerRef = useRef<HTMLDivElement>(null);

  /* Latest-first across every registered track (WP-04). */
  const ordered = useMemo(
    () =>
      dataset.bundles
        .flatMap((entry) => entry.publications.publications.map((item) => ({ item, bundle: entry })))
        .sort((left, right) => {
          const leftAt = left.item.updatedAt ?? left.item.date;
          const rightAt = right.item.updatedAt ?? right.item.date;
          const delta = Date.parse(rightAt) - Date.parse(leftAt);
          return delta !== 0 ? delta : left.item.id.localeCompare(right.item.id);
        }),
    [dataset.bundles],
  );
  const chosen = ordered.find((entry) => entry.item.id === publicationId) ?? ordered[0];
  const bundle = chosen?.bundle ?? dataset.bundles[0];
  const selected = chosen?.item;

  const subItems = outline.map((heading) => ({
    id: heading.id,
    label: heading.text,
    onSelect: () => {
      const target = document.getElementById(heading.id);
      target?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    },
  }));
  useWorkspaceSubNav(subItems, '문서 목차');

  if (!selected) {
    return (
      <div className="workspace">
        <Panel title="Publications">
          <EmptyState title="No documents" detail="공개된 연구 문서가 없습니다." />
        </Panel>
      </div>
    );
  }

  const filePath = researchFilePath(bundle, `publications/${selected.file}`);
  const relativeUrl = dataUrl(import.meta.env.BASE_URL, filePath);
  const absoluteUrl = typeof window === 'undefined' ? relativeUrl : `${window.location.origin}${relativeUrl}`;
  const viewerUrl = `${VIEWER_URL}?url=${encodeURIComponent(absoluteUrl)}`;

  const jumpToHeading = (id: string) => {
    const target = readerRef.current?.querySelector<HTMLElement>(`#${CSS.escape(id)}`);
    target?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <WorkspaceLayout
      className="workspace--publications"
      list={{
        title: 'Archive',
        collection: 'publications',
        activeId: selected.id,
        items: ordered.map(({ item, bundle: owner }) => ({
          id: item.id,
          label: item.title,
          meta: `${owner.research.shortTitle} · ${item.type} · rev ${item.revision}`,
          to: `/publications/${item.id}`,
          updatedAt: item.updatedAt ?? item.date,
          badge: <Badge tone={item.status === 'published' ? 'ok' : 'neutral'}>{item.status}</Badge>,
        })),
        footer: (
          <p className="context-note">
            {ordered.length} document(s) across {dataset.bundles.length} track(s) · 최신순 · 보고서 본문은 Reader Panel
            내부에서만 스크롤됩니다.
          </p>
        ),
      }}
      eyebrow={`${bundle.research.id} · ${selected.type}`}
      classification={`${bundle.research.id} · ${selected.type}`}
      title={selected.title}
      subNavLabel="문서 목차"
      updated={updatedLabel(selected.updatedAt ?? selected.date)}
      badges={
        <>
          <Badge tone={typeTone[selected.type]}>{selected.type}</Badge>
          <Badge tone={selected.status === 'published' ? 'ok' : 'neutral'}>{selected.status}</Badge>
          <Badge>rev {selected.revision}</Badge>
          <Badge>{formatDate(selected.date)}</Badge>
        </>
      }
      description={selected.summary}
      meta={[
        { key: 'Publication', value: selected.id },
        { key: 'Research', value: selected.researchId },
        { key: 'Revision', value: selected.revision },
        { key: 'Published', value: formatDate(selected.date) },
        { key: 'Updated', value: updatedLabel(selected.updatedAt ?? selected.date) },
        { key: 'Benchmark runs', value: selected.benchmarkRunIds.length > 0 ? selected.benchmarkRunIds.join(', ') : 'N/A' },
        { key: 'Evidence', value: selected.evidenceIds.length > 0 ? selected.evidenceIds.join(', ') : 'N/A' },
      ]}
      actions={
        <div className="info-actions">
          <a className="button button--primary" href={viewerUrl} target="_blank" rel="noreferrer noopener">
            HD2Markdown Viewer ↗
          </a>
          <a className="button button--ghost" href={relativeUrl} target="_blank" rel="noreferrer noopener">
            원본 Markdown
          </a>
          <a className="button button--ghost" href={relativeUrl} download={selected.file}>
            다운로드
          </a>
        </div>
      }
    >
      <div className="reader">
        <aside className="reader__meta" aria-label="Publication metadata">
          <KeyValueList
            items={[
              { key: 'Publication', value: selected.id },
              { key: 'Research', value: selected.researchId },
              { key: 'Revision', value: selected.revision },
              { key: 'Published', value: formatDate(selected.date) },
              { key: 'Updated', value: updatedLabel(selected.updatedAt ?? selected.date) },
              {
                key: 'Benchmark runs',
                value: selected.benchmarkRunIds.length > 0 ? selected.benchmarkRunIds.join(', ') : 'N/A',
                note: selected.benchmarkRunIds.length === 0 ? '연결된 실행 없음' : undefined,
              },
              {
                key: 'Evidence',
                value: selected.evidenceIds.length > 0 ? selected.evidenceIds.join(', ') : 'N/A',
                note: selected.evidenceIds.length === 0 ? '연결된 Evidence 없음' : undefined,
              },
              {
                key: 'Supplementary',
                value: selected.supplementary.length > 0 ? `${selected.supplementary.length} file(s)` : 'N/A',
              },
            ]}
          />
          <nav className="reader__toc" aria-label="문서 목차" data-doc-toc>
            <p className="reader__toc-title">목차</p>
            {outline.length === 0 ? (
              <p className="context-note">제목이 없어 목차가 비어 있습니다.</p>
            ) : (
              <ol>
                {outline.map((heading) => (
                  <li key={heading.id} className={`reader__toc-item is-level-${heading.level}`}>
                    <button type="button" onClick={() => jumpToHeading(heading.id)}>
                      {heading.text}
                    </button>
                  </li>
                ))}
              </ol>
            )}
          </nav>
          <p className="reader__notice">
            이 문서는 {selected.type === 'protocol' || selected.type === 'policy' ? '규칙과 계획' : '연구 결과'}을 담고
            있습니다. 결과 문서의 경우 연결된 Evidence가 없으면 검증 완료로 표시하지 않습니다.
          </p>
        </aside>
        <article className="reader__panel" aria-label={`${selected.id} document`}>
          <div className="reader__scroll" ref={readerRef}>
            <MarkdownView relativePath={filePath} onOutline={setOutline} />
          </div>
        </article>
      </div>
    </WorkspaceLayout>
  );
}
