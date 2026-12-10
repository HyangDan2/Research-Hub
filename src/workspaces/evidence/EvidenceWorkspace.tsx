import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { useWorkspaceSubNav, type SubNavItem } from '../../app/workspaceNav';
import { Badge, EmptyState, KeyValueList, Measurement, Panel, SectionTitle } from '../../components/Panel';
import { WorkspaceLayout } from '../../components/WorkspaceLayout';
import { formatDateTime, labelStatus } from '../../domain/format';
import { sortLatestFirst, updatedLabel } from '../../lib/collection';

export function EvidenceWorkspace() {
  const dataset = useDataset();
  const navigate = useNavigate();
  // /evidence 또는 /evidence/R-004 — 트랙을 전환해도 실험 목록은 그 트랙의 것만 보여준다.
  const { researchId } = useParams();
  const orderedBundles = useMemo(
    () => sortLatestFirst(dataset.bundles, (entry) => entry.research.updatedAt, (entry) => entry.research.id),
    [dataset.bundles],
  );

  /* Entering /evidence opens the newest research track (WP-04). */
  useEffect(() => {
    if (!researchId && orderedBundles[0]) navigate(`/evidence/${orderedBundles[0].research.id}`, { replace: true });
  }, [researchId, orderedBundles, navigate]);

  const bundle = (researchId ? dataset.bundleById.get(researchId) : dataset.bundles[0]) ?? dataset.bundles[0];
  const { research, evidence, benchmark } = bundle;

  /* Experiments carry no date of their own; the linked run's start time is the
     real last evidence, and an experiment without a run stays Unknown (WP-04). */
  const runStart = (runId: string | null) =>
    runId ? benchmark.runs.find((run) => run.id === runId)?.startedAt ?? null : null;
  const experiments = sortLatestFirst(
    evidence.experiments.map((experiment) => ({ ...experiment, updatedAt: runStart(experiment.benchmarkRunId) })),
    (experiment) => experiment.updatedAt,
    (experiment) => experiment.id,
  );

  const [selectedId, setSelectedId] = useState(experiments[0]?.id ?? '');
  const selected = experiments.find((item) => item.id === selectedId) ?? experiments[0];

  const subItems: SubNavItem[] = dataset.bundles.map((entry) => ({
    id: entry.research.id,
    label: `${entry.research.id} ${entry.research.shortTitle}`,
    active: entry.research.id === research.id,
    to: `/evidence/${entry.research.id}`,
  }));
  useWorkspaceSubNav(subItems, `${research.id} Evidence`);

  const verifiedArtifacts = evidence.artifacts.filter((item) => item.verification === 'verified');
  /* Artifacts are a collection too: latest review first, id as the stable tie,
     an unreviewed artifact last and labelled Unknown (WP-04). */
  const artifactsForSelected = sortLatestFirst(
    selected
      ? evidence.artifacts
          .filter((item) => item.experimentId === selected.id)
          .map((item) => ({ ...item, updatedAt: item.reviewedAt }))
      : [],
    (item) => item.updatedAt,
    (item) => item.id,
  );
  const selectedVerified = artifactsForSelected.some((item) => item.verification === 'verified');

  return (
    <WorkspaceLayout
      className="workspace--evidence"
      list={{
        title: 'Evidence',
        collection: 'experiments',
        activeId: selected?.id,
        onSelect: setSelectedId,
        items: experiments.map((experiment) => ({
          id: experiment.id,
          label: experiment.title,
          meta: experiment.benchmarkRunId ?? 'no run linked',
          updatedAt: experiment.updatedAt ?? null,
          badge: (
            <Badge tone={experiment.status === 'planned' ? 'neutral' : 'accent'}>{labelStatus(experiment.status)}</Badge>
          ),
        })),
        footer: (
          <p className="context-note">
            {research.shortTitle}: {evidence.experiments.length} experiments · {evidence.artifacts.length} artifacts ·{' '}
            {verifiedArtifacts.length} verified
          </p>
        ),
      }}
      eyebrow={`${research.id} · Traceability`}
      classification={`${research.id} · Traceability`}
      title={selected ? selected.title : 'Evidence registry'}
      subTabs={subItems}
      subNavLabel="Evidence tracks"
      updated={updatedLabel(selected?.updatedAt ?? evidence.updatedAt)}
      badges={
        <>
          <Badge tone={selectedVerified ? 'ok' : 'neutral'}>{selectedVerified ? 'Verified' : 'Not verified'}</Badge>
          <Badge>{evidence.experiments.length} experiments</Badge>
          <Badge>{evidence.artifacts.length} artifacts</Badge>
        </>
      }
      description="실험 ID, 데이터·모델·AGCore 리비전, 구성 해시, 실행 환경, 검증 상태와 Sanitized Artifact를 연결합니다. Evidence가 없는 결과는 검증 완료로 표시하지 않습니다."
      meta={[
        { key: 'Research', value: research.id },
        { key: 'Experiment', value: selected?.id ?? '—' },
        { key: 'Experiment date', value: updatedLabel(selected?.updatedAt) },
        { key: 'Evidence updated', value: formatDateTime(evidence.updatedAt) },
        { key: 'Artifacts', value: `${evidence.artifacts.length} (${verifiedArtifacts.length} verified)` },
      ]}
    >
      {!selected ? (
        <Panel title="Evidence registry">
          <EmptyState title="No experiments" detail="등록된 실험이 없습니다." />
        </Panel>
      ) : (
        <div className="evidence-grid">
          <Panel eyebrow="Experiment record" title={selected.id} actions={<Badge>{labelStatus(selected.status)}</Badge>}>
            <KeyValueList
              columns={2}
              items={[
                { key: 'Experiment ID', value: selected.id },
                { key: 'Status', value: labelStatus(selected.status) },
                { key: 'Benchmark run', value: selected.benchmarkRunId ?? 'N/A' },
                { key: 'Dataset revision', value: selected.datasetRevision ?? 'N/A' },
                { key: 'Model ID', value: selected.modelId ?? 'N/A' },
                { key: 'Model revision', value: selected.modelRevision ?? 'N/A' },
                { key: 'AGCore revision', value: selected.agcoreRevision ?? 'N/A' },
                { key: 'Configuration hash', value: selected.configHash ?? 'N/A' },
                { key: 'Evaluator version', value: selected.evaluatorVersion ?? 'N/A' },
                { key: 'Execution environment', value: selected.executionEnvironment ?? 'N/A' },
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

          <Panel
            eyebrow="Sanitized artifacts"
            title={`${artifactsForSelected.length} artifact(s)`}
            actions={<Badge tone={selectedVerified ? 'ok' : 'neutral'}>{selectedVerified ? 'Verified' : 'Not verified'}</Badge>}
            footer={
              <p className="panel-note">
                Artifact가 없으면 이 실험은 검증 완료로 표시할 수 없습니다. 검증에는 사람의 검토 시각이 필요합니다.
              </p>
            }
          >
            {artifactsForSelected.length === 0 ? (
              <EmptyState
                title="No evidence artifact"
                detail="원본 실행 로그는 비공개로 보관되며, 민감 정보 제거 검토를 통과한 파일만 공개됩니다."
                hint={`최종 갱신 ${formatDateTime(evidence.updatedAt)}`}
              />
            ) : (
              <ul className="artifact-list">
                {artifactsForSelected.map((artifact) => (
                  <li key={artifact.id}>
                    <code>{artifact.id}</code>
                    <span>{artifact.label}</span>
                    <span className={`artifact-list__date ${artifact.updatedAt ? '' : 'is-unknown'}`}>
                      {updatedLabel(artifact.updatedAt)}
                    </span>
                    <Badge tone={artifact.verification === 'verified' ? 'ok' : 'neutral'}>{artifact.verification}</Badge>
                    <code className="artifact-list__sha">{artifact.sha256.slice(0, 16)}…</code>
                  </li>
                ))}
              </ul>
            )}
            <div className="evidence-chain" aria-label="Evidence chain">
              <span>Benchmark Run</span>
              <span aria-hidden="true">→</span>
              <span>Experiment</span>
              <span aria-hidden="true">→</span>
              <span>Sanitized Artifact</span>
              <span aria-hidden="true">→</span>
              <span>Publication</span>
            </div>
          </Panel>

          <Panel className="evidence-runs" eyebrow="Dataset snapshot" title="Benchmark state">
            <KeyValueList
              items={[
                { key: 'Benchmark status', value: labelStatus(benchmark.status) },
                { key: 'Runs', value: benchmark.runs.length },
                { key: 'Trials per condition', value: benchmark.trials ?? 'N/A' },
                { key: 'Updated', value: formatDateTime(benchmark.updatedAt) },
              ]}
            />
          </Panel>
        </div>
      )}
    </WorkspaceLayout>
  );
}
