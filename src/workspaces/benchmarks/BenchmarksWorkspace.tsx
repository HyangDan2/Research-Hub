import { Link, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { useSubView } from '../../app/useSubView';
import { ContextBar, ContextDetails } from '../../components/ContextBar';
import { DataTable, type Column } from '../../components/DataTable';
import { Badge, EmptyState, Measurement, Panel, SectionTitle } from '../../components/Panel';
import { SubNav } from '../../components/SubNav';
import { benchmarkStatusTone, formatDateTime, labelStatus } from '../../domain/format';
import { hasAnyMeasurement, scorecardRows, unmeasuredConditionCount } from '../../domain/scorecard';
import type { BenchmarkRun } from '../../domain/schema';
import type { ResearchBundle } from '../../domain/loadData';
import { GroupLegendSwatch, IntelligenceRadar } from '../../visualizations/IntelligenceRadar';
import { LatencyChart, ParetoChart, QualityCostChart, TokenChart } from '../../visualizations/BenchmarkCharts';
import { seriesColor } from '../../visualizations/options';
import { MetricGrid } from '../../visualizations/MetricGrid';
import { useChartPalette } from '../../app/theme';

const VIEWS = [
  { id: 'comparison', label: 'Comparison' },
  { id: 'history', label: 'History' },
  { id: 'ablation', label: 'Ablation' },
  { id: 'cost', label: 'Cost & Tokens' },
  { id: 'latency', label: 'Latency' },
  { id: 'pareto', label: 'Pareto' },
] as const;

export function BenchmarksWorkspace() {
  const dataset = useDataset();
  const { researchId } = useParams();
  const [view, setView] = useSubView(VIEWS, 'comparison');
  const palette = useChartPalette();

  const bundle = (researchId ? dataset.bundleById.get(researchId) : dataset.bundles[0]) as ResearchBundle | undefined;

  if (!bundle) {
    return (
      <div className="workspace">
        <Panel title="Benchmark not found">
          <p className="muted-text">
            <code>{researchId}</code> 연구의 벤치마크 데이터가 없습니다.
          </p>
          <Link className="text-link" replace to="/benchmarks">
            ← Benchmarks로 이동
          </Link>
        </Panel>
      </div>
    );
  }

  const { research, benchmark } = bundle;
  const rows = scorecardRows(research, benchmark);
  const pending = !hasAnyMeasurement(benchmark);
  const openConditions = unmeasuredConditionCount(research);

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
    {
      key: 'evidence',
      header: 'Evidence',
      align: 'right',
      render: (run) => (run.evidenceIds.length > 0 ? run.evidenceIds.join(', ') : 'N/A'),
    },
  ];

  return (
    <div className="workspace workspace--app" data-workspace="benchmarks">
      <ContextBar
        title={`${research.shortTitle} Core Suite`}
        id={research.id}
        status={`Benchmark ${labelStatus(benchmark.status)}`}
        statusTone={benchmarkStatusTone(benchmark.status)}
        details={
          <ContextDetails
            items={[
              { key: 'Research', value: research.title, note: research.subtitle },
              { key: 'Benchmark status', value: labelStatus(benchmark.status) },
              { key: 'Runs', value: `${benchmark.runs.length} run(s)` },
              { key: 'Trials per condition', value: benchmark.trials ?? 'N/A' },
              {
                key: 'Comparability',
                value: `${openConditions} of ${research.experimentalDesign.comparability.length} conditions unset`,
              },
              { key: 'Updated', value: formatDateTime(benchmark.updatedAt) },
              { key: 'Normalisation', value: '0–100 정규화. 공식이 없는 축은 N/A로 남깁니다.' },
            ]}
          >
            <SectionTitle meta={`${benchmark.groups.length} groups`}>Experimental groups</SectionTitle>
            <ul className="group-list">
              {benchmark.groups.map((group, index) => (
                <li key={group.id}>
                  <GroupLegendSwatch group={group} color={seriesColor(palette, index)} />
                  <span>{group.label}</span>
                </li>
              ))}
            </ul>

            <SectionTitle meta={`${openConditions} unset`}>Comparability conditions</SectionTitle>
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
            <p className="panel-note">조건이 다른 실행은 같은 표에 나란히 놓지 않습니다.</p>
          </ContextDetails>
        }
      />

      <SubNav items={VIEWS} value={view} onChange={setView} label="Benchmark sub views" />

      <div className={`view view--bench view--bench-${view}`} data-region="workspace-body">
        {view === 'comparison' && (
          <div className="bench-split">
            <Panel
              className="panel--radar"
              eyebrow="Intelligence Radar"
              title="Six dimensions"
              actions={<Badge tone={pending ? 'neutral' : 'ok'}>{pending ? 'Pending' : 'Measured'}</Badge>}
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
              title="Groups × dimensions"
              actions={<Badge>{benchmark.groups.length} groups</Badge>}
            >
              {rows.length === 0 ? (
                <EmptyState title="No metrics" detail="연구 메타데이터에 평가 축이 없습니다." />
              ) : (
                <MetricGrid rows={rows} groups={benchmark.groups} />
              )}
            </Panel>
          </div>
        )}

        {view === 'history' && (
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
        )}

        {view === 'ablation' && (
          <Panel
            eyebrow="Ablation Study"
            title="Component contribution"
            actions={<Badge>Not measured</Badge>}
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
        )}

        {view === 'cost' && (
          <div className="bench-pair">
            <Panel className="panel--chart" eyebrow="Quality / Cost" title="Cost of quality">
              <QualityCostChart benchmark={benchmark} />
            </Panel>
            <Panel className="panel--chart" eyebrow="Tokens" title="Token consumption">
              <TokenChart benchmark={benchmark} />
            </Panel>
          </div>
        )}

        {view === 'latency' && (
          <Panel className="panel--chart" eyebrow="Latency" title="Latency distribution">
            <LatencyChart benchmark={benchmark} />
          </Panel>
        )}

        {view === 'pareto' && (
          <Panel className="panel--chart" eyebrow="Pareto" title="Pareto frontier">
            <ParetoChart benchmark={benchmark} />
          </Panel>
        )}
      </div>
    </div>
  );
}
