import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { ContextBar, ContextDetails } from '../../components/ContextBar';
import { MarkdownView, type Heading } from '../../components/MarkdownView';
import { Badge, EmptyState, KeyValueList, Panel, SectionTitle } from '../../components/Panel';
import { Overlay } from '../../components/Overlay';
import { formatDate } from '../../domain/format';
import { researchFilePath } from '../../domain/loadData';

const typeTone = {
  'technical-report': 'ok',
  protocol: 'accent',
  policy: 'neutral',
  dataset: 'warn',
} as const;

export function PublicationsWorkspace() {
  const dataset = useDataset();
  const { publicationId } = useParams();
  const bundle = dataset.bundles[0];
  const publications = bundle.publications.publications;
  const selected = publicationId ? publications.find((item) => item.id === publicationId) : undefined;
  const readerDoc = selected ?? publications[0];
  const [headings, setHeadings] = useState<Heading[]>([]);
  const [tocOpen, setTocOpen] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setHeadings([]);
  }, [readerDoc?.id]);

  const filePath = readerDoc ? researchFilePath(bundle, `publications/${readerDoc.file}`) : '';
  const listing = useMemo(
    () => [...publications].sort((left, right) => right.date.localeCompare(left.date)),
    [publications],
  );

  if (publications.length === 0) {
    return (
      <div className="workspace">
        <Panel title="Publications">
          <EmptyState title="No documents" detail="공개된 연구 문서가 없습니다." />
        </Panel>
      </div>
    );
  }

  const jump = (id: string) => {
    setTocOpen(false);
    const target = scrollRef.current?.querySelector<HTMLElement>(`#${CSS.escape(id)}`);
    target?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <div className={`workspace workspace--app workspace--plain ${selected ? 'archive--reading' : ''}`} data-workspace="publications">
      <ContextBar
        title={selected ? selected.title : 'Archive'}
        id={selected?.id ?? `${publications.length} documents`}
        status={selected ? selected.status : undefined}
        statusTone={selected?.status === 'published' ? 'ok' : 'neutral'}
        back={selected ? { to: '/publications', label: 'Archive' } : undefined}
        details={
          readerDoc ? (
            <ContextDetails
              items={[
                { key: 'Publication', value: readerDoc.id },
                { key: 'Title', value: readerDoc.title },
                { key: 'Summary', value: readerDoc.summary },
                { key: 'Type', value: readerDoc.type },
                { key: 'Status', value: readerDoc.status },
                { key: 'Revision', value: readerDoc.revision },
                { key: 'Published', value: formatDate(readerDoc.date) },
                { key: 'Research', value: readerDoc.researchId },
                {
                  key: 'Benchmark runs',
                  value: readerDoc.benchmarkRunIds.length > 0 ? readerDoc.benchmarkRunIds.join(', ') : 'N/A',
                  note: readerDoc.benchmarkRunIds.length === 0 ? '연결된 실행 없음' : undefined,
                },
                {
                  key: 'Evidence',
                  value: readerDoc.evidenceIds.length > 0 ? readerDoc.evidenceIds.join(', ') : 'N/A',
                  note: readerDoc.evidenceIds.length === 0 ? '연결된 Evidence 없음' : undefined,
                },
                {
                  key: 'Supplementary',
                  value: readerDoc.supplementary.length > 0 ? `${readerDoc.supplementary.length} file(s)` : 'N/A',
                },
              ]}
            >
              <SectionTitle meta="Archive">All documents</SectionTitle>
              <ul className="program-list">
                {listing.map((item) => (
                  <li key={item.id}>
                    <Link className="program-link" to={`/publications/${item.id}`}>
                      <span className="program-link__id">{item.id}</span>
                      <span className="program-link__title">{item.title}</span>
                      <Badge>{item.type}</Badge>
                    </Link>
                  </li>
                ))}
              </ul>
            </ContextDetails>
          ) : undefined
        }
      />

      <div className="archive" data-region="workspace-body">
        <nav className="archive__list" aria-label="Publication archive">
          <ul>
            {listing.map((item) => (
              <li key={item.id}>
                <Link
                  to={`/publications/${item.id}`}
                  className={`archive-item ${item.id === readerDoc.id ? 'is-current' : ''}`}
                  aria-current={item.id === readerDoc.id ? 'page' : undefined}
                >
                  <span className="archive-item__id">{item.id}</span>
                  <span className="archive-item__title">{item.title}</span>
                  <span className="archive-item__meta">
                    {item.type} · rev {item.revision} · {formatDate(item.date)}
                  </span>
                  <Badge tone={item.status === 'published' ? 'ok' : 'neutral'}>{item.status}</Badge>
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        <section className="archive__reader" aria-label="Document reader">
          <div className="doc-head">
            <span className="doc-head__eyebrow">Reader</span>
            <div className="doc-head__meta">
              <span className="doc-head__id">{readerDoc.id}</span>
              <Badge tone={typeTone[readerDoc.type]}>{readerDoc.type}</Badge>
              <Badge>rev {readerDoc.revision}</Badge>
              <span className="doc-head__date">{formatDate(readerDoc.date)}</span>
              <button
                type="button"
                className="icon-button"
                aria-haspopup="dialog"
                aria-label="Table of contents"
                onClick={() => setTocOpen(true)}
                disabled={headings.length === 0}
              >
                <span aria-hidden="true">☰</span>
              </button>
            </div>
          </div>

          <div className="reader__scroll" ref={scrollRef}>
            <MarkdownView relativePath={filePath} onHeadings={setHeadings} />
            <div className="doc-foot">
              <KeyValueList
                columns={1}
                items={[
                  { key: 'Research', value: readerDoc.researchId },
                  { key: 'Evidence', value: readerDoc.evidenceIds.length > 0 ? readerDoc.evidenceIds.join(', ') : 'N/A' },
                  { key: 'Supplementary', value: readerDoc.supplementary.length > 0 ? `${readerDoc.supplementary.length} file(s)` : 'N/A' },
                ]}
              />
            </div>
          </div>
        </section>
      </div>

      <Overlay open={tocOpen} onClose={() => setTocOpen(false)} label="Table of contents" className="toc-sheet">
        <div className="sheet__head">
          <div>
            <p className="sheet__eyebrow">{readerDoc.id}</p>
            <h2 className="sheet__title">Contents</h2>
          </div>
          <button className="overlay__close" type="button" onClick={() => setTocOpen(false)} aria-label="닫기">
            <span aria-hidden="true">×</span>
          </button>
        </div>
        <div className="sheet__body">
          <ol className="toc">
            {headings.map((heading) => (
              <li key={heading.id} className={`toc__item toc__item--h${heading.level}`}>
                <button type="button" onClick={() => jump(heading.id)}>
                  {heading.text}
                </button>
              </li>
            ))}
          </ol>
        </div>
      </Overlay>
    </div>
  );
}
