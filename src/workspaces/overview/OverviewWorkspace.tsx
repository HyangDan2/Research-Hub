import { Link } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { ContextBar, ContextDetails } from '../../components/ContextBar';
import { Badge, KpiCard, Measurement, Panel, SectionTitle } from '../../components/Panel';
import { formatDate, labelStatus } from '../../domain/format';
import {
  hasAnyMeasurement,
  kpiSet,
  roadmapProgress,
  scorecardRows,
  unmeasuredConditionCount,
} from '../../domain/scorecard';
import { IntelligenceRadar } from '../../visualizations/IntelligenceRadar';

export function OverviewWorkspace() {
  const dataset = useDataset();
  const bundle = dataset.bundles[0];
  const { research, benchmark, publications } = bundle;
  const kpi = kpiSet(bundle);
  const progress = roadmapProgress(research);
  const pending = !hasAnyMeasurement(benchmark);
  const rows = scorecardRows(research, benchmark);
  const recent = [...publications.publications].sort((left, right) => right.date.localeCompare(left.date)).slice(0, 4);
  const nextStage = research.roadmap.find((stage) => stage.research !== 'verified');

  return (
    <div className="workspace workspace--app workspace--plain workspace--overview" data-workspace="overview">
      <ContextBar
        title="Research Hub"
        id={research.id}
        phase={research.phase}
        status={`Benchmark ${pending ? 'Pending' : labelStatus(benchmark.status)}`}
        statusTone={pending ? 'neutral' : 'ok'}
        details={
          <ContextDetails
            items={[
              { key: 'Research', value: research.title, note: research.subtitle },
              { key: 'Status', value: labelStatus(research.status) },
              { key: 'Phase', value: research.phase },
              { key: 'Next stage', value: nextStage ? `${nextStage.stage}. ${nextStage.title}` : '—' },
              { key: 'Started', value: formatDate(research.startedAt) },
              { key: 'Updated', value: formatDate(research.updatedAt) },
              { key: 'Benchmark', value: pending ? 'Pending — 측정된 실행이 없습니다.' : labelStatus(benchmark.status) },
              {
                key: 'Comparability',
                value: `${unmeasuredConditionCount(research)} of ${research.experimentalDesign.comparability.length} conditions unset`,
              },
            ]}
          >
            <SectionTitle meta={`${progress.developmentComplete}/${progress.total}`}>Programs</SectionTitle>
            <ul className="program-list">
              <li>
                <Link to={`/research/${research.id}`} className="program-link is-current">
                  <span className="program-link__id">{research.id}</span>
                  <span className="program-link__title">{research.shortTitle}</span>
                  <Badge tone="accent">{labelStatus(research.status)}</Badge>
                </Link>
              </li>
              {dataset.manifest.planned.map((item) => (
                <li key={item.id}>
                  <span className="program-link is-disabled">
                    <span className="program-link__id">{item.id}</span>
                    <span className="program-link__title">{item.shortTitle}</span>
                    <Badge>Not started</Badge>
                  </span>
                </li>
              ))}
            </ul>

            <SectionTitle meta={`${recent.length}`}>Recent documents</SectionTitle>
            <ul className="program-list">
              {recent.map((publication) => (
                <li key={publication.id}>
                  <Link className="program-link" to={`/publications/${publication.id}`}>
                    <span className="program-link__id">{publication.id}</span>
                    <span className="program-link__title">{publication.title}</span>
                    <Badge tone={publication.status === 'published' ? 'ok' : 'neutral'}>{publication.status}</Badge>
                  </Link>
                </li>
              ))}
            </ul>

            <Link className="button context-sheet__action" to={`/benchmarks/${research.id}`}>
              Benchmarks →
            </Link>
          </ContextDetails>
        }
      />

      <div className="overview" data-region="workspace-body">
        <Panel
          className="overview__featured"
          eyebrow="Featured research"
          title={
            <Link className="panel-title-link" to={`/research/${research.id}`}>
              {research.shortTitle} — {research.title.replace(/^[^—]+—\s*/, '')}
            </Link>
          }
          actions={<Badge tone="accent">{labelStatus(research.status)}</Badge>}
          scroll
          footer={
            <div className="panel-footer-links">
              <Link className="text-link" to={`/research/${research.id}`}>
                Research detail →
              </Link>
              <Link className="text-link" to={`/benchmarks/${research.id}`}>
                Open Benchmarks →
              </Link>
            </div>
          }
        >
          <p className="question-label">Research question</p>
          <blockquote className="question-quote">{research.question}</blockquote>
          <p className="featured-panel__summary">{research.summary}</p>
          <dl className="featured-meta">
            <div>
              <dt>Comparison</dt>
              <dd>{research.experimentalDesign.comparisonGroups.length} groups</dd>
            </div>
            <div>
              <dt>Measurement axes</dt>
              <dd>{research.metrics.length} dimensions</dd>
            </div>
            <div>
              <dt>Open conditions</dt>
              <dd>
                {unmeasuredConditionCount(research)} of {research.experimentalDesign.comparability.length}
              </dd>
            </div>
          </dl>
        </Panel>

        <Panel
          className="overview__scorecard"
          eyebrow="HDAI Intelligence Scorecard"
          title={`${research.metrics.length} dimensions · ${pending ? '0 measured' : 'measured'}`}
          actions={<Badge tone={pending ? 'neutral' : 'ok'}>{pending ? 'Not measured' : 'Measured'}</Badge>}
        >
          <div className="scorecard">
            <IntelligenceRadar research={research} benchmark={benchmark} />
            <ul className="dimension-list">
              {rows.map((row) => (
                <li key={row.id} className="dimension">
                  <span className="dimension__label">{row.label}</span>
                  <span className="dimension__value">
                    <Measurement value={row.value} />
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </Panel>

        <div className="kpi-strip" aria-label="Research KPIs">
          <KpiCard label="Benchmark runs" value={kpi.benchmarkRuns} note={`${kpi.completedRuns} completed`} />
          <KpiCard label="Publications" value={kpi.publications} note={`${kpi.publishedPublications} published`} tone="accent" />
          <KpiCard label="Evidence artifacts" value={kpi.evidenceArtifacts} note={`${kpi.verifiedArtifacts} verified`} />
          <KpiCard label="Intelligence gain" value="Pending" note="not computed" />
        </div>

        <Panel className="overview__status" eyebrow="Research status" title={research.shortTitle}>
          <dl className="status-grid">
            <div>
              <dt>Phase</dt>
              <dd>{research.phase}</dd>
            </div>
            <div>
              <dt>Next stage</dt>
              <dd>{nextStage ? `${nextStage.stage}. ${nextStage.title}` : '—'}</dd>
            </div>
            <div>
              <dt>Started</dt>
              <dd>{formatDate(research.startedAt)}</dd>
            </div>
            <div>
              <dt>Updated</dt>
              <dd>{formatDate(research.updatedAt)}</dd>
            </div>
          </dl>
          <div className="progress-block">
            <div className="progress-block__head">
              <span>Development</span>
              <strong>
                {progress.developmentComplete}/{progress.total}
              </strong>
            </div>
            <div className="progress" role="img" aria-label={`Development ${progress.developmentComplete} of ${progress.total} stages`}>
              <span style={{ width: `${(progress.developmentComplete / progress.total) * 100}%` }} />
            </div>
            <div className="progress-block__head">
              <span>Research verified</span>
              <strong>
                {progress.researchVerified}/{progress.total}
              </strong>
            </div>
            <div
              className="progress progress--research"
              role="img"
              aria-label={`Research verified ${progress.researchVerified} of ${progress.total} stages`}
            >
              <span style={{ width: `${(progress.researchVerified / progress.total) * 100}%` }} />
            </div>
          </div>
        </Panel>

        <Panel
          className="overview__recent"
          eyebrow="Archive"
          title="최근 문서"
          actions={
            <Link className="text-link" to="/publications">
              All →
            </Link>
          }
        >
          <ul className="recent-list">
            {recent.map((publication) => (
              <li key={publication.id}>
                <Link className="recent-item" to={`/publications/${publication.id}`}>
                  <span className="recent-item__id">{publication.id}</span>
                  <span className="recent-item__body">
                    <span className="recent-item__title">{publication.title}</span>
                    <span className="recent-item__meta">
                      rev {publication.revision} · {formatDate(publication.date)} · {publication.type}
                    </span>
                  </span>
                  <Badge tone={publication.status === 'published' ? 'ok' : 'neutral'}>{publication.status}</Badge>
                </Link>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </div>
  );
}
