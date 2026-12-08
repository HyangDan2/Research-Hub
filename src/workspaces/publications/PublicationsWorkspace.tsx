import { useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { ContextPanel } from '../../components/ContextPanel';
import { MarkdownView } from '../../components/MarkdownView';
import { Badge, EmptyState, KeyValueList, Panel } from '../../components/Panel';
import { WorkspaceHeader } from '../../components/WorkspaceHeader';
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
  // 등록한 모든 트랙의 문서를 한 아카이브로 노출한다(문서 id는 트랙별로 고유하다).
  const documents = dataset.bundles.flatMap((entry) =>
    entry.publications.publications.map((item) => ({ item, bundle: entry })),
  );
  const ordered = [...documents].sort((left, right) => right.item.date.localeCompare(left.item.date));
  const chosen = documents.find((entry) => entry.item.id === publicationId) ?? ordered[0];
  const bundle = chosen?.bundle ?? dataset.bundles[0];
  const selected = chosen?.item;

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

  return (
    <div className="workspace workspace--split">
      <ContextPanel
        title="Archive"
        items={ordered.map(({ item, bundle: owner }) => ({
          id: item.id,
          label: item.title,
          meta: `${owner.research.shortTitle} · ${item.type} · rev ${item.revision} · ${formatDate(item.date)}`,
          to: `/publications/${item.id}`,
          badge: <Badge tone={item.status === 'published' ? 'ok' : 'neutral'}>{item.status}</Badge>,
        }))}
        footer={
          <p className="context-note">
            {documents.length} document(s) across {dataset.bundles.length} track(s) · 보고서 본문은 Reader Panel
            내부에서만 스크롤됩니다.
          </p>
        }
      />

      <div className="workspace-main">
        <WorkspaceHeader
          eyebrow={`${bundle.research.id} · ${selected.type}`}
          title={selected.title}
          description={selected.summary}
          badges={
            <>
              <Badge tone={typeTone[selected.type]}>{selected.type}</Badge>
              <Badge tone={selected.status === 'published' ? 'ok' : 'neutral'}>{selected.status}</Badge>
              <Badge>rev {selected.revision}</Badge>
              <Badge>{formatDate(selected.date)}</Badge>
            </>
          }
        />

        <div className="reader">
          <aside className="reader__meta" aria-label="Publication metadata">
            <KeyValueList
              items={[
                { key: 'Publication', value: selected.id },
                { key: 'Research', value: selected.researchId },
                { key: 'Revision', value: selected.revision },
                { key: 'Published', value: formatDate(selected.date) },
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
            <p className="reader__notice">
              이 문서는 {selected.type === 'protocol' || selected.type === 'policy' ? '규칙과 계획' : '연구 결과'}을 담고
              있습니다. 결과 문서의 경우 연결된 Evidence가 없으면 검증 완료로 표시하지 않습니다.
            </p>
          </aside>
          <article className="reader__panel" aria-label={`${selected.id} document`}>
            <div className="reader__scroll">
              <MarkdownView relativePath={filePath} />
            </div>
          </article>
        </div>
      </div>
    </div>
  );
}
