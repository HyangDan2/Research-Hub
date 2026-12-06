import { Link, useSearchParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { useSubView } from '../../app/useSubView';
import { ContextBar, ContextDetails } from '../../components/ContextBar';
import { Badge, EmptyState, KeyValueList, Measurement, Panel, SectionTitle } from '../../components/Panel';
import { SubNav } from '../../components/SubNav';
import { formatDateTime, labelStatus } from '../../domain/format';

const VIEWS = [
  { id: 'summary', label: 'Summary' },
  { id: 'configuration', label: 'Configuration' },
  { id: 'environment', label: 'Environment' },
  { id: 'artifacts', label: 'Artifacts' },
  { id: 'verification', label: 'Verification' },
] as const;

export function EvidenceWorkspace() {
  const dataset = useDataset();
  const [params, setParams] = useSearchParams();
  const [view, setView] = useSubView(VIEWS, 'summary');
  const bundle = dataset.bundles[0];
  const { research, evidence, benchmark } = bundle;

  const experiments = evidence.experiments;
  const requested = params.get('experiment');
  const selected = experiments.find((item) => item.id === requested) ?? experiments[0];
  const isDetail = Boolean(requested) && Boolean(selected);

  const verifiedArtifacts = evidence.artifacts.filter((item) => item.verification === 'verified');
  const artifactsForSelected = selected ? evidence.artifacts.filter((item) => item.experimentId === selected.id) : [];
  const selectedVerified = artifactsForSelected.some((item) => item.verification === 'verified');

  const select = (id: string) => {
    const draft = new URLSearchParams(params);
    draft.set('experiment', id);
    draft.delete('view');
    setParams(draft);
  };

  return (
    <div className={`workspace workspace--app workspace--plain ${isDetail ? 'evidence--detail' : ''}`} data-workspace="evidence">
      <ContextBar
        title={isDetail && selected ? selected.title : 'Evidence'}
        id={isDetail && selected ? selected.id : `${experiments.length} experiments`}
        status={isDetail ? (selectedVerified ? 'Verified' : 'Not verified') : `${evidence.artifacts.length} artifacts`}
        statusTone={isDetail && selectedVerified ? 'ok' : 'neutral'}
        back={isDetail ? { to: '/evidence', label: 'Evidence' } : undefined}
        details={
          <ContextDetails
            items={[
              { key: 'Research', value: research.title, note: research.subtitle },
              { key: 'Experiments', value: `${experiments.length} registered` },
              { key: 'Artifacts', value: `${evidence.artifacts.length} published · ${verifiedArtifacts.length} verified` },
              { key: 'Benchmark status', value: labelStatus(benchmark.status) },
              { key: 'Runs', value: benchmark.runs.length },
              { key: 'Updated', value: formatDateTime(evidence.updatedAt) },
              {
                key: 'Rule',
                value: 'Artifact가 없으면 이 실험은 검증 완료로 표시할 수 없습니다.',
                note: '검증에는 사람의 검토 시각이 필요합니다.',
              },
            ]}
          >
            <SectionTitle meta={`${experiments.length}`}>Experiments</SectionTitle>
            <ul className="program-list">
              {experiments.map((experiment) => (
                <li key={experiment.id}>
                  <button type="button" className="program-link" onClick={() => select(experiment.id)}>
                    <span className="program-link__id">{experiment.id}</span>
                    <span className="program-link__title">{experiment.title}</span>
                    <Badge tone={experiment.status === 'planned' ? 'neutral' : 'accent'}>{labelStatus(experiment.status)}</Badge>
                  </button>
                </li>
              ))}
            </ul>
          </ContextDetails>
        }
      />

      {!selected ? (
        <Panel title="Evidence registry">
          <EmptyState title="No experiments" detail="등록된 실험이 없습니다." />
        </Panel>
      ) : (
        <div className="evidence" data-region="workspace-body">
          <nav className="evidence__list" aria-label="Experiment selector">
            <ul>
              {experiments.map((experiment) => (
                <li key={experiment.id}>
                  <button
                    type="button"
                    className={`archive-item ${experiment.id === selected.id ? 'is-current' : ''}`}
                    onClick={() => select(experiment.id)}
                    aria-pressed={experiment.id === selected.id}
                  >
                    <span className="archive-item__id">{experiment.id}</span>
                    <span className="archive-item__title">{experiment.title}</span>
                    <span className="archive-item__meta">{experiment.benchmarkRunId ?? 'no run linked'}</span>
                    <Badge tone={experiment.status === 'planned' ? 'neutral' : 'accent'}>{labelStatus(experiment.status)}</Badge>
                  </button>
                </li>
              ))}
            </ul>
            <p className="panel-note evidence__list-note">
              {evidence.artifacts.length} artifact(s) · {verifiedArtifacts.length} verified
            </p>
          </nav>

          <div className="evidence__detail">
            <SubNav items={VIEWS} value={view} onChange={setView} label="Evidence sub views" />

            <div className="view view--evidence">
              {view === 'summary' && (
                <Panel
                  eyebrow="Experiment record"
                  title={selected.id}
                  actions={<Badge>{labelStatus(selected.status)}</Badge>}
                  footer={<p className="panel-note">{selected.title}</p>}
                >
                  <KeyValueList
                    columns={2}
                    items={[
                      { key: 'Experiment ID', value: selected.id },
                      { key: 'Status', value: labelStatus(selected.status) },
                      { key: 'Benchmark run', value: selected.benchmarkRunId ?? 'N/A' },
                      { key: 'Result status', value: selected.result ? selected.result.status : 'no result' },
                    ]}
                  />
                  <SectionTitle meta={selected.result ? selected.result.status : 'no result'}>Benchmark result</SectionTitle>
                  {selected.result && Object.keys(selected.result.metrics).length > 0 ? (
                    <ul className="result-list">
                      {Object.entries(selected.result.metrics).map(([metricId, value]) => (
                        <li key={metricId}>
                          <span>{research.metrics.find((metric) => metric.id === metricId)?.label ?? metricId}</span>
                          <Measurement value={value} />
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="muted-text">측정 결과가 아직 없습니다. 수치를 표시하지 않습니다.</p>
                  )}
                </Panel>
              )}

              {view === 'configuration' && (
                <Panel eyebrow="Configuration" title="Pinned revisions">
                  <KeyValueList
                    columns={2}
                    items={[
                      { key: 'Dataset revision', value: selected.datasetRevision ?? 'N/A' },
                      { key: 'Model ID', value: selected.modelId ?? 'N/A' },
                      { key: 'Model revision', value: selected.modelRevision ?? 'N/A' },
                      { key: 'AGCore revision', value: selected.agcoreRevision ?? 'N/A' },
                      { key: 'Configuration hash', value: selected.configHash ?? 'N/A' },
                      { key: 'Evaluator version', value: selected.evaluatorVersion ?? 'N/A' },
                    ]}
                  />
                </Panel>
              )}

              {view === 'environment' && (
                <Panel eyebrow="Environment" title="Execution and dataset state">
                  <KeyValueList
                    columns={2}
                    items={[
                      { key: 'Execution environment', value: selected.executionEnvironment ?? 'N/A' },
                      { key: 'Benchmark status', value: labelStatus(benchmark.status) },
                      { key: 'Runs', value: benchmark.runs.length },
                      { key: 'Trials per condition', value: benchmark.trials ?? 'N/A' },
                      { key: 'Benchmark updated', value: formatDateTime(benchmark.updatedAt) },
                    ]}
                  />
                </Panel>
              )}

              {view === 'artifacts' && (
                <Panel
                  eyebrow="Sanitized artifacts"
                  title={`${artifactsForSelected.length} artifact(s)`}
                  actions={<Badge tone={selectedVerified ? 'ok' : 'neutral'}>{selectedVerified ? 'Verified' : 'Not verified'}</Badge>}
                  footer={
                    <p className="panel-note">
                      원본 실행 로그는 비공개로 보관되며, 민감 정보 제거 검토를 통과한 파일만 공개됩니다.
                    </p>
                  }
                >
                  {artifactsForSelected.length === 0 ? (
                    <EmptyState
                      title="No evidence artifact"
                      detail="Artifact가 없으면 이 실험은 검증 완료로 표시할 수 없습니다."
                      hint={`최종 갱신 ${formatDateTime(evidence.updatedAt)}`}
                    />
                  ) : (
                    <ul className="artifact-list">
                      {artifactsForSelected.map((artifact) => (
                        <li key={artifact.id}>
                          <code>{artifact.id}</code>
                          <span>{artifact.label}</span>
                          <Badge tone={artifact.verification === 'verified' ? 'ok' : 'neutral'}>{artifact.verification}</Badge>
                          <code className="artifact-list__sha">{artifact.sha256.slice(0, 16)}…</code>
                        </li>
                      ))}
                    </ul>
                  )}
                </Panel>
              )}

              {view === 'verification' && (
                <Panel eyebrow="Verification" title={selectedVerified ? 'Verified' : 'Not verified'}>
                  <ul className="check-list">
                    <li className={selectedVerified ? 'is-ok' : 'is-open'}>
                      <span aria-hidden="true">{selectedVerified ? '✓' : '○'}</span>
                      Sanitized artifact linked to this experiment
                    </li>
                    <li className="is-open">
                      <span aria-hidden="true">○</span>
                      Human review recorded
                    </li>
                    <li className="is-open">
                      <span aria-hidden="true">○</span>
                      Benchmark run attached ({selected.benchmarkRunId ?? 'N/A'})
                    </li>
                  </ul>
                  <div className="evidence-chain" aria-label="Evidence chain">
                    <span>Benchmark Run</span>
                    <span aria-hidden="true">→</span>
                    <span>Experiment</span>
                    <span aria-hidden="true">→</span>
                    <span>Sanitized Artifact</span>
                    <span aria-hidden="true">→</span>
                    <span>Publication</span>
                  </div>
                  <p className="panel-note">
                    Evidence가 없는 결과는 검증 완료로 표시하지 않습니다.{' '}
                    <Link className="text-link" to="/publications">
                      연결된 문서 보기 →
                    </Link>
                  </p>
                </Panel>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
