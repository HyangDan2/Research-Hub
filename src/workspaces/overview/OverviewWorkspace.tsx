import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { Badge, KpiCard, Measurement, Panel } from '../../components/Panel';
import { Pagination } from '../../components/Pagination';
import { formatDate, labelStatus } from '../../domain/format';
import { pageInfo, pageSlice } from '../../lib/pagination';
import { groupMeasurementSummary, hasAnyMeasurement, kpiSet, measuredMetricCount, roadmapProgress, scorecardRows, unmeasuredConditionCount } from '../../domain/scorecard';
import { IntelligenceRadar } from '../../visualizations/IntelligenceRadar';

export function OverviewWorkspace() {
  const dataset = useDataset();
  const bundle = dataset.bundles[0];
  const { research, benchmark } = bundle;
  /* Record counts are hub-wide: with two registered tracks a single-track tally reads as
     the whole archive. Intelligence gain stays null — it is never computed (BENCH-03). */
  const hub = dataset.bundles.reduce(
    (total, entry) => {
      const set = kpiSet(entry);
      total.runs += set.benchmarkRuns;
      total.completed += set.completedRuns;
      total.publications += set.publications;
      total.published += set.publishedPublications;
      total.artifacts += set.evidenceArtifacts;
      total.verified += set.verifiedArtifacts;
      return total;
    },
    { runs: 0, completed: 0, publications: 0, published: 0, artifacts: 0, verified: 0 },
  );
  const progress = roadmapProgress(research);
  const pending = !hasAnyMeasurement(benchmark);
  const rows = scorecardRows(research, benchmark);
  const measuredAxes = measuredMetricCount(research, benchmark);
  const groups = groupMeasurementSummary(research, benchmark);
  const [recentPage, setRecentPage] = useState(0);
  const recent = dataset.bundles
    .flatMap((entry) => entry.publications.publications.map((item) => ({ item, research: entry.research })))
    .sort((left, right) => {
      const delta = Date.parse(right.item.updatedAt ?? right.item.date) - Date.parse(left.item.updatedAt ?? left.item.date);
      return delta !== 0 ? delta : left.item.id.localeCompare(right.item.id);
    });
  const recentInfo = pageInfo(recent.length, recentPage, 10);
  const recentVisible = pageSlice(recent, recentInfo.page, 10);
  const nextStage = research.roadmap.find((stage) => stage.research !== 'verified');

  return (
    <div className="workspace workspace--overview" data-main>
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
          eyebrow={`${research.shortTitle} Intelligence Scorecard`}
          title={`${rows.length} dimensions, ${measuredAxes} measured`}
          actions={<Badge tone={pending ? 'neutral' : 'ok'}>{pending ? 'Not measured' : `${measuredAxes}/${rows.length} measured`}</Badge>}
          footer={
            <p className="panel-note">
              {pending
                ? '정규화 공식이 확정되기 전에는 어떤 차원 점수도 표시하지 않습니다. 현재 모든 축은 N/A입니다.'
                : `${groups.filter((group) => group.measured > 0).length}/${groups.length}개 비교군만 실측되었습니다. 실행하지 않은 비교군은 값을 빌리지 않으며, 복합 Intelligence Score는 정의가 없어 미평가입니다 (BENCH-03).`}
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

        <div className="kpi-strip" aria-label="Hub totals across registered tracks">
          <KpiCard
            label="Benchmark runs"
            value={hub.runs}
            note={`${hub.completed} completed · ${dataset.bundles.length} tracks`}
          />
          <KpiCard label="Publications" value={hub.publications} note={`${hub.published} published`} tone="accent" />
          <KpiCard label="Evidence artifacts" value={hub.artifacts} note={`${hub.verified} verified`} />
          <KpiCard label="Intelligence gain" value="Pending" note="not computed (BENCH-03)" tone="neutral" />
        </div>

        {/* Registered tracks sit in their own grid row: a stacked panel inside the
            status cell would overlap the neighbouring panel and cut rows off-screen. */}
        <section className="tracks-strip" aria-label="Registered tracks">
          <div className="tracks-strip__head">
            <p className="question-label">Registered tracks</p>
            <p className="tracks-strip__note">
              {dataset.bundles.length} published · {dataset.manifest.planned.length} planned
            </p>
          </div>
          <ul className="track-list">
            {dataset.bundles.map((entry) => {
              const axes = measuredMetricCount(entry.research, entry.benchmark);
              const done = entry.benchmark.runs.filter((run) => run.status === 'completed').length;
              return (
                <li key={entry.research.id}>
                  <Link className="track-item" to={`/benchmarks/${entry.research.id}`}>
                    <span className="track-item__id">{entry.research.id}</span>
                    <strong>{entry.research.shortTitle}</strong>
                    <span className="track-item__meta">
                      {axes}/{entry.research.metrics.length} axes · {done}/{entry.benchmark.runs.length} runs
                    </span>
                  </Link>
                </li>
              );
            })}
            {dataset.manifest.planned
              .filter((item) => !dataset.bundles.some((entry) => entry.research.id === item.id))
              .map((item) => (
                <li key={item.id} className="track-item is-disabled" aria-disabled="true" title={item.note}>
                  <span className="track-item__id">{item.id}</span>
                  <strong>{item.shortTitle}</strong>
                  <Badge tone="neutral">planned</Badge>
                </li>
              ))}
          </ul>
        </section>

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
          <ul className="recent-list" data-hf02-collection="recent" data-page-size={10}>
            {recentVisible.map(({ item: publication, research: owner }) => (
              <li key={`${owner.id}-${publication.id}`} data-hf02-item data-id={publication.id} data-updated={publication.updatedAt ?? publication.date}>
                <Link className="recent-item" to={`/publications/${publication.id}`}>
                  <span className="recent-item__id">{publication.id}</span>
                  <span className="recent-item__body">
                    <span className="recent-item__title">{publication.title}</span>
                    <span className="recent-item__meta">
                      {owner.shortTitle} · rev {publication.revision} · {formatDate(publication.date)} · {publication.type}
                    </span>
                  </span>
                  <Badge tone={publication.status === 'published' ? 'ok' : 'neutral'}>{publication.status}</Badge>
                </Link>
              </li>
            ))}
          </ul>
          <Pagination info={recentInfo} onPage={setRecentPage} label="최근 문서 페이지" className="pagination--panel" />
          <Link className="benchmark-shortcut" to={`/benchmarks/${research.id}`}>
            <span>
              <strong>{research.shortTitle} benchmark</strong>
              <em>
                {benchmark.groups.length} experimental groups ·{' '}
                {pending ? 'pending measurements' : `${measuredAxes}/${research.metrics.length} axes measured`}
              </em>
            </span>
            <span aria-hidden="true">→</span>
          </Link>
        </Panel>
      </div>
    </div>
  );
}
