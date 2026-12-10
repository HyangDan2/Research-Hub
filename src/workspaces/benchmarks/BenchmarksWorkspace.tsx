import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { useChartPalette } from '../../app/theme';
import { useWorkspaceSubNav, type SubNavItem } from '../../app/workspaceNav';
import { DataTable, type Column } from '../../components/DataTable';
import { Modal } from '../../components/Modal';
import { Badge, EmptyState, Measurement, Panel, SectionTitle } from '../../components/Panel';
import { TrackSwitch } from '../../components/TrackSwitch';
import { WorkspaceLayout } from '../../components/WorkspaceLayout';
import { benchmarkStatusTone, formatDateTime, labelStatus } from '../../domain/format';
import { groupMeasurementSummary, hasAnyMeasurement, scorecardRows, unmeasuredConditionCount } from '../../domain/scorecard';
import type { BenchmarkRun } from '../../domain/schema';
import type { ResearchBundle } from '../../domain/loadData';
import { sortLatestFirst, updatedLabel } from '../../lib/collection';
import { GroupLegendSwatch, IntelligenceRadar } from '../../visualizations/IntelligenceRadar';
import { LatencyChart, ParetoChart, QualityCostChart, TokenChart } from '../../visualizations/BenchmarkCharts';
import { seriesColor } from '../../visualizations/options';

const VIEWS = [
  { id: 'comparison', label: 'Comparison' },
  { id: 'history', label: 'History' },
  { id: 'ablation', label: 'Ablation' },
  { id: 'cost', label: 'Cost & Tokens' },
  { id: 'latency', label: 'Latency' },
  { id: 'pareto', label: 'Pareto' },
] as const;

type BenchmarkView = (typeof VIEWS)[number]['id'];

export function BenchmarksWorkspace() {
  const dataset = useDataset();
  const navigate = useNavigate();
  const { researchId } = useParams();
  const [view, setView] = useState<BenchmarkView>('comparison');
  const [conditionsOpen, setConditionsOpen] = useState(false);
  const palette = useChartPalette();

  const ordered = useMemo(
    () => sortLatestFirst(dataset.bundles, (entry) => entry.benchmark.updatedAt, (entry) => entry.research.id),
    [dataset.bundles],
  );
  const bundle = (researchId ? dataset.bundleById.get(researchId) : ordered[0]) as ResearchBundle | undefined;

  useEffect(() => {
    if (!researchId && ordered[0]) navigate(`/benchmarks/${ordered[0].research.id}`, { replace: true });
  }, [researchId, ordered, navigate]);

  const ownBundle = bundle ?? ordered[0];
  const subItems: SubNavItem[] = VIEWS.map((item) => ({
    id: item.id,
    label: item.label,
    active: view === item.id,
    onSelect: () => setView(item.id),
  }));
  useWorkspaceSubNav(subItems, ownBundle ? `${ownBundle.research.id} Benchmarks` : 'Benchmarks');

  if (!bundle) {
    return (
      <div className="workspace">
        <Panel title="Benchmark not found">
          <p className="muted-text">
            <code>{researchId}</code> 연구의 벤치마크 데이터가 없습니다.
          </p>
          <Link className="text-link" to={`/benchmarks/${ordered[0]?.research.id ?? ''}`}>
            ← 최신 벤치마크로 이동
          </Link>
        </Panel>
      </div>
    );
  }

  const { research, benchmark } = bundle;
  const rows = scorecardRows(research, benchmark);
  const pending = !hasAnyMeasurement(benchmark);
  const openConditions = unmeasuredConditionCount(research);
  const groups = groupMeasurementSummary(research, benchmark);
  const measuredAxes = groups.reduce((max, group) => Math.max(max, group.measured), 0);

  const metricColumns: Array<Column<(typeof rows)[number]>> = [
    {
      key: 'dimension',
      header: 'Dimension',
      render: (row) => (
        <span className="cell-stack">
          <strong>{row.label}</strong>
          <span className="muted-text cell-clip">
            {row.candidates.join(' · ')} · {row.unit}
          </span>
        </span>
      ),
    },
    ...benchmark.groups.map<Column<(typeof rows)[number]>>((group) => ({
      key: group.id,
      header: group.label,
      align: 'right',
      width: '22%',
      render: (row) =>
        row.normalizationDefined ? (
          <Measurement value={row.values[group.id] ?? null} pending="Not measured" />
        ) : (
          <Measurement value={null} />
        ),
    })),
  ];

  const runColumns: Array<Column<BenchmarkRun>> = [
    { key: 'id', header: 'Run', render: (run) => <code>{run.id}</code> },
    {
      key: 'group',
      header: 'Group',
      render: (run) => benchmark.groups.find((group) => group.id === run.groupId)?.label ?? run.groupId,
    },
    { key: 'status', header: 'Status', render: (run) => labelStatus(run.status) },
    { key: 'started', header: 'Started', render: (run) => (run.startedAt ? formatDateTime(run.startedAt) : 'Unknown') },
    { key: 'trials', header: 'Trials', align: 'right', render: (run) => run.condition.trials ?? 'N/A' },
    { key: 'evidence', header: 'Evidence', align: 'right', render: (run) => (run.evidenceIds.length > 0 ? run.evidenceIds.join(', ') : 'N/A') },
  ];

  /* Latest-first for the run table; a missing start time sorts last, labelled Unknown. */
  const orderedRuns = sortLatestFirst(benchmark.runs, (run) => run.startedAt, (run) => run.id);

  return (
    <WorkspaceLayout
      className="workspace--benchmarks"
      list={{
        title: 'Benchmark suites',
        collection: 'suites',
        activeId: research.id,
        items: [
          ...ordered.map((entry) => ({
            id: entry.research.id,
            label: `${entry.research.shortTitle} Core Suite`,
            meta: entry.research.title,
            to: `/benchmarks/${entry.research.id}`,
            updatedAt: entry.benchmark.updatedAt,
            badge: <Badge tone={benchmarkStatusTone(entry.benchmark.status)}>{labelStatus(entry.benchmark.status)}</Badge>,
          })),
          ...dataset.manifest.planned.map((item) => ({
            id: item.id,
            label: item.shortTitle,
            meta: item.title,
            disabled: true,
            updatedAt: null,
            badge: <Badge tone="neutral">Not started</Badge>,
          })),
        ],
        footer: (
          <div className="context-groups">
            <p className="context-groups__title">Experimental groups</p>
            <ul>
              {benchmark.groups.map((group, index) => (
                <li key={group.id}>
                  <GroupLegendSwatch group={group} color={seriesColor(palette, index)} />
                  <span>{group.label}</span>
                </li>
              ))}
            </ul>
            <p className="context-note">
              {benchmark.runs.length} run(s) · {benchmark.trials ?? 'N/A'} trials per condition
            </p>
          </div>
        ),
      }}
      eyebrow={`${research.id} · Benchmarks`}
      classification={`${research.id} · Benchmarks`}
      title={`${research.shortTitle} Core Suite`}
      subTabs={subItems}
      subNavLabel="Benchmark views"
      updated={updatedLabel(benchmark.updatedAt)}
      badges={
        <>
          <Badge tone={benchmarkStatusTone(benchmark.status)}>Benchmark {labelStatus(benchmark.status)}</Badge>
          <Badge>{benchmark.runs.length} runs</Badge>
          <Badge tone="neutral">Trials {benchmark.trials ?? 'N/A'}</Badge>
          <Badge tone={measuredAxes > 0 ? 'ok' : 'neutral'}>
            {measuredAxes}/{research.metrics.length} axes measured
          </Badge>
        </>
      }
      description={`${benchmark.groups.length}개 실험군을 동일 조건에서 비교합니다. 실행하지 않은 군은 값을 빌리지 않고 "Not measured"로 남기며, 폴리곤은 그 군의 completed run이 모든 축을 가질 때만 그려집니다.`}
      meta={[
        { key: 'Research', value: research.id },
        { key: 'Benchmark status', value: labelStatus(benchmark.status) },
        { key: 'Runs', value: benchmark.runs.length },
        { key: 'Groups', value: benchmark.groups.length },
        { key: 'Trials per condition', value: benchmark.trials ?? 'N/A' },
        { key: 'Open conditions', value: `${openConditions} of ${research.experimentalDesign.comparability.length}` },
        { key: 'Updated', value: updatedLabel(benchmark.updatedAt) },
      ]}
      infoExtra={
        <div className="info-sheet__extra">
          <TrackSwitch route="/benchmarks" label="Benchmark tracks" inline />
          <button type="button" className="button button--ghost" onClick={() => setConditionsOpen(true)}>
            Conditions ({research.experimentalDesign.comparability.length}) →
          </button>
        </div>
      }
    >
      <div className="bench-body">
        {view === 'comparison' && (
          <div className="bench-grid bench-grid--comparison">
            <Panel
              className="panel--radar"
              eyebrow="Intelligence Radar"
              title={`${research.metrics.length} dimensions`}
              actions={<Badge tone={pending ? 'neutral' : 'ok'}>{pending ? 'Pending' : 'Measured'}</Badge>}
              footer={
                <p className="panel-note">
                  0–100 정규화. 정규화 공식이 없는 축은 점수를 표시하지 않고, 실행하지 않은 비교군은 폴리곤을 그리지 않는다.
                  Intelligence Score(복합 점수)는 정의가 없어 표시하지 않는다 (BENCH-03).
                </p>
              }
            >
              <IntelligenceRadar research={research} benchmark={benchmark} />
              {pending && (
                <p className="pending-note">
                  <span className="pending-note__dot" aria-hidden="true" /> Benchmark Pending — 아직 측정된 실행이 없습니다.
                </p>
              )}
            </Panel>

            <Panel
              className="panel--table"
              eyebrow="Metric Comparison"
              title="Experimental groups × dimensions"
              actions={<Badge>{benchmark.groups.length} groups</Badge>}
              footer={
                <p className="panel-note">
                  모든 축은 0–100 정규화 값이고, 각 열은 그 군의 completed run만 읽는다. 실행하지 않은 군은 Not measured로
                  남는다 — 조건이 다른 결과와 나란히 비교하지 않는다.
                </p>
              }
            >
              <DataTable
                className="data-table--fit"
                columns={metricColumns}
                rows={rows}
                getRowKey={(row) => row.id}
                caption="Metric comparison across experimental groups"
                emptyState={<EmptyState title="No metrics" detail="연구 메타데이터에 평가 축이 없습니다." />}
              />
            </Panel>
          </div>
        )}

        {view === 'history' && (
          <div className="bench-grid bench-grid--single">
            <Panel eyebrow="Benchmark History" title="Published runs" actions={<Badge>{benchmark.runs.length}</Badge>}>
              <DataTable
                columns={runColumns}
                rows={orderedRuns}
                getRowKey={(run) => run.id}
                caption="Benchmark runs, latest first"
                emptyState={
                  <EmptyState
                    title="No benchmark runs"
                    detail="실행이 공개되면 이 표에 Run ID, 조건, 시행 횟수, Evidence 연결이 표시됩니다."
                    hint={`최종 갱신 ${formatDateTime(benchmark.updatedAt)}`}
                  />
                }
              />
            </Panel>
          </div>
        )}

        {view === 'ablation' && (
          <div className="bench-grid bench-grid--single">
            <Panel
              eyebrow="Ablation Study"
              title="Component contribution"
              actions={<Badge tone="neutral">Not measured</Badge>}
              footer={
                <p className="panel-note">
                  구성 요소 간 상호작용이 존재할 수 있으므로 단일 제거 결과를 독립 기여도로 단정하지 않습니다.
                </p>
              }
            >
              <DataTable
                columns={[
                  { key: 'component', header: 'Component', render: (row) => row.component },
                  {
                    key: 'contribution',
                    header: 'Contribution',
                    align: 'right',
                    width: '140px',
                    render: (row) => <Measurement value={row.contribution} />,
                  },
                  { key: 'note', header: 'Note', render: (row) => <span className="muted-text">{row.note ?? '—'}</span> },
                ]}
                rows={benchmark.ablation}
                getRowKey={(row) => row.component}
                caption="Ablation study"
              />
            </Panel>
          </div>
        )}

        {view === 'cost' && (
          <div className="bench-grid bench-grid--two">
            <Panel className="panel--chart" eyebrow="Quality / Cost" title="Cost of quality">
              <QualityCostChart benchmark={benchmark} />
            </Panel>
            <Panel className="panel--chart" eyebrow="Tokens" title="Token consumption">
              <TokenChart benchmark={benchmark} />
            </Panel>
          </div>
        )}

        {view === 'latency' && (
          <div className="bench-grid bench-grid--single">
            <Panel className="panel--chart" eyebrow="Latency" title="Latency distribution">
              <LatencyChart benchmark={benchmark} />
            </Panel>
          </div>
        )}

        {view === 'pareto' && (
          <div className="bench-grid bench-grid--single">
            <Panel className="panel--chart" eyebrow="Pareto" title="Pareto frontier">
              <ParetoChart benchmark={benchmark} />
            </Panel>
          </div>
        )}
      </div>

      <Modal open={conditionsOpen} title="Benchmark conditions" onClose={() => setConditionsOpen(false)}>
        <SectionTitle meta={`${openConditions} unset`}>Comparability</SectionTitle>
        <table className="data-table data-table--compact">
          <thead>
            <tr>
              <th scope="col">Condition</th>
              <th scope="col">Value</th>
            </tr>
          </thead>
          <tbody>
            {research.experimentalDesign.comparability.map((field) => (
              <tr key={field.key}>
                <td>{field.key}</td>
                <td>{field.value ?? <span className="measurement--missing">N/A</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted-text">조건이 다른 실행은 같은 표에 나란히 놓지 않습니다.</p>
      </Modal>
    </WorkspaceLayout>
  );
}
