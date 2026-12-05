import { Link } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { Badge, KpiCard, Measurement, Panel } from '../../components/Panel';
import { formatDate, labelStatus } from '../../domain/format';
import { hasAnyMeasurement, kpiSet, roadmapProgress, scorecardRows, unmeasuredConditionCount } from '../../domain/scorecard';
import { IntelligenceRadar } from '../../visualizations/IntelligenceRadar';

export function OverviewWorkspace() {
  const dataset = useDataset();
  const bundle = dataset.bundles[0];
  const { research, benchmark, publications } = bundle;
  const kpi = kpiSet(bundle);
  const progress = roadmapProgress(research);
  const pending = !hasAnyMeasurement(benchmark);
  const rows = scorecardRows(research, benchmark);
  const recent = [...publications.publications].sort((left, right) => right.date.localeCompare(left.date)).slice(0, 3);
  const nextStage = research.roadmap.find((stage) => stage.research !== 'verified');

  return (
    <div className="workspace workspace--overview">
      <div className="overview-hero">
        <div className="overview-hero__text">
          <p className="overview-hero__eyebrow">HD2Lab · Research</p>
          <h1 className="overview-hero__title">Research Hub</h1>
          <p className="overview-hero__lede">
            연구 가설에서 검증된 근거까지. 측정되지 않은 값은 숫자로 채우지 않고, 공개된 수치는 실행 기록으로 되짚을 수
            있게 합니다.
          </p>
        </div>
        <div className="overview-hero__chips">
          <span className="hero-chip">
            <strong>{research.id}</strong> {research.shortTitle}
          </span>
          <span className="hero-chip">{research.phase}</span>
          <span className={`hero-chip ${pending ? 'hero-chip--pending' : 'hero-chip--ok'}`}>
            Benchmark {pending ? 'Pending' : labelStatus(benchmark.status)}
          </span>
        </div>
      </div>

      <div className="overview-grid">
        <Panel
          className="featured-panel"
          scroll
          eyebrow="Featured research"
          title={
            <Link className="panel-title-link" to={`/research/${research.id}`}>
              {research.title}
            </Link>
          }
          actions={<Badge tone="accent">{labelStatus(research.status)}</Badge>}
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
              <dd>{unmeasuredConditionCount(research)} of {research.experimentalDesign.comparability.length}</dd>
            </div>
          </dl>
        </Panel>

        <Panel
          className="scorecard-panel"
          eyebrow="HDAI Intelligence Scorecard"
          title="6 dimensions, 0 measured"
          actions={<Badge tone={pending ? 'neutral' : 'ok'}>{pending ? 'Not measured' : 'Measured'}</Badge>}
          footer={
            <p className="panel-note">
              정규화 공식이 확정되기 전에는 어떤 차원 점수도 표시하지 않습니다. 현재 모든 축은 <code>N/A</code>입니다.
            </p>
          }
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
                  <span className="dimension__meta" title={row.candidates.join(' · ')}>
                    {row.candidates.slice(0, 2).join(' · ')}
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
          <KpiCard label="Intelligence gain" value="Pending" note="not computed (BENCH-03)" tone="neutral" />
        </div>

        <Panel className="status-panel" eyebrow="Research status" title={research.shortTitle}>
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
          className="recent-panel"
          eyebrow="Archive"
          title="최근 문서"
          actions={
            <Link className="text-link" to="/publications">
              All publications →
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
          <Link className="benchmark-shortcut" to={`/benchmarks/${research.id}`}>
            <span>
              <strong>Benchmark workspace</strong>
              <em>3 experimental groups · pending measurements</em>
            </span>
            <span aria-hidden="true">→</span>
          </Link>
        </Panel>
      </div>
    </div>
  );
}
