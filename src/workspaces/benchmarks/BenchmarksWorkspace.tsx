import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { useChartPalette } from '../../app/theme';
import { ContextPanel } from '../../components/ContextPanel';
import { DataTable, type Column } from '../../components/DataTable';
import { Modal } from '../../components/Modal';
import { Badge, EmptyState, Measurement, Panel, SectionTitle } from '../../components/Panel';
import { WorkspaceHeader } from '../../components/WorkspaceHeader';
import { TrackSwitch } from '../../components/TrackSwitch';
import { benchmarkStatusTone, formatDateTime, labelStatus } from '../../domain/format';
import { groupMeasurementSummary, hasAnyMeasurement, scorecardRows, unmeasuredConditionCount } from '../../domain/scorecard';
import type { BenchmarkRun } from '../../domain/schema';
import type { ResearchBundle } from '../../domain/loadData';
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
  const { researchId } = useParams();
  const [view, setView] = useState<BenchmarkView>('comparison');
  const [conditionsOpen, setConditionsOpen] = useState(false);
  const palette = useChartPalette();

  const bundle = (researchId ? dataset.bundleById.get(researchId) : dataset.bundles[0]) as ResearchBundle | undefined;
  if (!bundle) {
    return (
      <div className="workspace">
        <Panel title="Benchmark not found">
          <p className="muted-text">
            <code>{researchId}</code> 연구의 벤치마크 데이터가 없습니다.
          </p>
          <Link className="text-link" to="/benchmarks">
            ← Benchmarks 목록으로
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
    { key: 'started', header: 'Started', render: (run) => formatDateTime(run.startedAt) },
    { key: 'trials', header: 'Trials', align: 'right', render: (run) => run.condition.trials ?? 'N/A' },
    { key: 'evidence', header: 'Evidence', align: 'right', render: (run) => (run.evidenceIds.length > 0 ? run.evidenceIds.join(', ') : 'N/A') },
  ];

  return (
    <div className="workspace workspace--split">
      <ContextPanel
        title="Benchmark"
        activeId={research.id}
        items={[
          ...dataset.bundles.map((entry) => ({
            id: entry.research.id,
            label: `${entry.research.shortTitle} Core Suite`,
            meta: entry.research.title,
            to: `/benchmarks/${entry.research.id}`,
            badge: <Badge tone={benchmarkStatusTone(entry.benchmark.status)}>{labelStatus(entry.benchmark.status)}</Badge>,
          })),
          ...dataset.manifest.planned.map((item) => ({
            id: item.id,
            label: item.shortTitle,
            meta: item.title,
            disabled: true,
            badge: <Badge tone="neutral">Not started</Badge>,
          })),
        ]}
        footer={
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
            <ul className="context-note context-note--groups">
              {groups.map((group) => (
                <li key={group.groupId}>
                  {group.measured}/{group.total} measured
                  {group.completedRuns === 0 ? ' · not run' : ` · ${group.completedRuns} run(s)`}
                </li>
              ))}
            </ul>
          </div>
        }
      />

      <div className="workspace-main workspace-main--three">
        <WorkspaceHeader
          eyebrow={`${research.id} · Benchmarks`}
          title={`${research.shortTitle} Core Suite`}
          description={`${benchmark.groups.length}개 실험군을 동일 조건에서 비교합니다. 실행하지 않은 군은 값을 빌리지 않고 "Not measured"로 남기며, 폴리곤은 그 군의 completed run이 모든 축을 가질 때만 그려집니다.`}
          badges={
            <>
              <Badge tone={benchmarkStatusTone(benchmark.status)}>Benchmark {labelStatus(benchmark.status)}</Badge>
              <Badge>{benchmark.runs.length} runs</Badge>
              <Badge tone="neutral">Trials {benchmark.trials ?? 'N/A'}</Badge>
              <Badge tone={measuredAxes > 0 ? 'ok' : 'neutral'}>{measuredAxes}/{research.metrics.length} axes measured</Badge>
            </>
          }
          actions={
            <button type="button" className="button button--ghost" onClick={() => setConditionsOpen(true)}>
              Conditions ({research.experimentalDesign.comparability.length}) →
            </button>
          }
        />

        <div className="subnav-pair">
          <nav className="subnav" aria-label="Benchmark views">
            {VIEWS.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`subnav__item ${view === item.id ? 'is-current' : ''}`}
                aria-pressed={view === item.id}
                onClick={() => setView(item.id)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <TrackSwitch route="/benchmarks" label="Benchmark tracks" inline />
        </div>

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
                    모든 축은 0–100 정규화 값이고, 각 열은 **그 군의 completed run만** 읽는다. 실행하지 않은 군은
                    Not measured로 남는다 — 조건이 다른 결과와 나란히 비교하지 않는다.
                  </p>
                }
              >
                <DataTable
                  className="data-table--fit"
                  columns={metricColumns}
                  rows={rows}
                  getRowKey={(row) => row.id}
                  pageSize={8}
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
                  rows={benchmark.runs}
                  getRowKey={(run) => run.id}
                  caption="Benchmark runs"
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
                  pageSize={6}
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
    </div>
  );
}
