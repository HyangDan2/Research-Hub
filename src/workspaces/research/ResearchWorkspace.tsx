import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { useSubView } from '../../app/useSubView';
import { ContextBar, ContextDetails } from '../../components/ContextBar';
import { DocumentSheet } from '../../components/DocumentSheet';
import { Badge, Measurement, Panel, SectionTitle } from '../../components/Panel';
import { SubNav } from '../../components/SubNav';
import { formatDate, labelStatus } from '../../domain/format';
import { researchFilePath } from '../../domain/loadData';
import { roadmapProgress, unmeasuredConditionCount } from '../../domain/scorecard';
import type { ResearchBundle } from '../../domain/loadData';

const VIEWS = [
  { id: 'question', label: 'Question' },
  { id: 'hypothesis', label: 'Hypothesis' },
  { id: 'architecture', label: 'Architecture' },
  { id: 'methodology', label: 'Methodology' },
  { id: 'experiments', label: 'Experiments' },
  { id: 'limitations', label: 'Limitations' },
] as const;

export function ResearchWorkspace() {
  const dataset = useDataset();
  const { researchId } = useParams();
  const [view, setView] = useSubView(VIEWS, 'question');
  const [doc, setDoc] = useState<null | 'hypothesis' | 'methodology'>(null);

  const bundle = (researchId ? dataset.bundleById.get(researchId) : dataset.bundles[0]) as ResearchBundle | undefined;

  if (!bundle) {
    return (
      <div className="workspace">
        <Panel title="Research not found">
          <p className="muted-text">
            <code>{researchId}</code> 연구는 공개 데이터에 없습니다.
          </p>
          <Link className="text-link" replace to="/research">
            ← Research로 이동
          </Link>
        </Panel>
      </div>
    );
  }

  const { research } = bundle;
  const progress = roadmapProgress(research);
  const openConditions = unmeasuredConditionCount(research);
  const planned = dataset.manifest.planned;

  return (
    <div className="workspace workspace--app" data-workspace="research">
      <ContextBar
        title={research.shortTitle}
        id={research.id}
        phase={research.phase}
        status={labelStatus(research.status)}
        statusTone="accent"
        details={
          <ContextDetails
            items={[
              { key: 'Research', value: research.title, note: research.subtitle },
              { key: 'Status', value: labelStatus(research.status) },
              { key: 'Phase', value: research.phase },
              { key: 'Research question', value: research.question },
              { key: 'Comparison groups', value: `${research.experimentalDesign.comparisonGroups.length} groups` },
              { key: 'Measurement axes', value: `${research.metrics.length} dimensions` },
              {
                key: 'Comparability',
                value: `${openConditions} of ${research.experimentalDesign.comparability.length} conditions unset`,
                note: '값이 null인 조건은 아직 확정되지 않았으며 같은 조건으로 간주하지 않습니다.',
              },
              { key: 'Started', value: formatDate(research.startedAt) },
              { key: 'Updated', value: formatDate(research.updatedAt) },
            ]}
          >
            <SectionTitle meta={`${progress.developmentComplete}/${progress.total} developed`}>Research programs</SectionTitle>
            <ul className="program-list">
              <li>
                <Link to={`/research/${research.id}`} className="program-link is-current">
                  <span className="program-link__id">{research.id}</span>
                  <span className="program-link__title">{research.shortTitle}</span>
                  <Badge tone="accent">{labelStatus(research.status)}</Badge>
                </Link>
              </li>
              {planned.map((item) => (
                <li key={item.id}>
                  <span className="program-link is-disabled">
                    <span className="program-link__id">{item.id}</span>
                    <span className="program-link__title">{item.shortTitle}</span>
                    <Badge>Not started</Badge>
                  </span>
                </li>
              ))}
            </ul>
            <p className="panel-note">Statelia와 LUMINÉA는 데이터 구조만 준비된 미착수 연구입니다. 실험·측정 결과가 없습니다.</p>
            <Link className="button context-sheet__action" to={`/benchmarks/${research.id}`}>
              Benchmarks →
            </Link>
          </ContextDetails>
        }
      />

      <SubNav items={VIEWS} value={view} onChange={setView} label="Research sub views" />

      <div className={`view ${view === 'question' ? 'view--question' : ''}`} data-region="workspace-body">
        {view === 'question' && (
          <>
            <section className="view__section view__section--focus" aria-label="Research question">
              <SectionTitle meta="Primary research question">Research Question</SectionTitle>
              <blockquote className="question-quote question-quote--large">{research.question}</blockquote>
              <p className="view__body-text">{research.summary}</p>
            </section>

            <section className="view__section" aria-label="At a glance">
              <SectionTitle meta="Not measured">At a glance</SectionTitle>
              <dl className="glance-row">
                <div>
                  <dt>Comparison groups</dt>
                  <dd>{research.experimentalDesign.comparisonGroups.length} groups</dd>
                </div>
                <div>
                  <dt>Measurement axes</dt>
                  <dd>{research.metrics.length} dimensions</dd>
                </div>
                <div>
                  <dt>Open conditions</dt>
                  <dd>
                    {openConditions} of {research.experimentalDesign.comparability.length}
                  </dd>
                </div>
                <div>
                  <dt>Benchmark</dt>
                  <dd>Pending</dd>
                </div>
              </dl>
            </section>
          </>
        )}

        {view === 'hypothesis' && (
          <section className="view__section" aria-label="Hypothesis">
            <SectionTitle meta="Not validated">Hypothesis</SectionTitle>
            <p className="lead-statement">{research.hypothesis.statement}</p>
            <button type="button" className="button" onClick={() => setDoc('hypothesis')}>
              가설 문서 전체 보기 →
            </button>
          </section>
        )}

        {view === 'architecture' && (
          <section className="view__section" aria-label="Architecture">
            <SectionTitle meta={`${research.architecture.length} components · design level`}>Architecture</SectionTitle>
            <div className="card-grid card-grid--3">
              {research.architecture.map((component) => (
                <article className="mini-card" key={component.id}>
                  <header>
                    <span className="mini-card__id">{component.id}</span>
                    <Badge>{component.status}</Badge>
                  </header>
                  <h4>{component.name}</h4>
                  <p>{component.responsibility}</p>
                </article>
              ))}
            </div>
          </section>
        )}

        {view === 'methodology' && (
          <section className="view__section" aria-label="Methodology">
            <SectionTitle meta={`${research.methodology.steps.length} steps`}>Methodology</SectionTitle>
            <ol className="step-list">
              {research.methodology.steps.map((step) => (
                <li key={step.id}>
                  <span className="step-list__id">{step.id}</span>
                  <div>
                    <h4>{step.title}</h4>
                    <p>{step.detail}</p>
                  </div>
                </li>
              ))}
            </ol>
            <button type="button" className="button" onClick={() => setDoc('methodology')}>
              방법론 문서 전체 보기 →
            </button>
          </section>
        )}

        {view === 'experiments' && (
          <section className="view__section" aria-label="Experiments">
            <SectionTitle meta={`${research.experimentalDesign.comparisonGroups.length} groups`}>Experimental Design</SectionTitle>
            <div className="card-grid card-grid--3">
              {research.experimentalDesign.comparisonGroups.map((group) => (
                <article className="mini-card" key={group.id}>
                  <header>
                    <span className="mini-card__id">{group.id}</span>
                  </header>
                  <h4>{group.label}</h4>
                  <p>{group.description}</p>
                </article>
              ))}
            </div>
            <p className="muted-text">
              독립 변수: <strong>{research.experimentalDesign.independentVariable}</strong>
            </p>

            <SectionTitle meta={`${openConditions} unset of ${research.experimentalDesign.comparability.length}`}>
              Comparability conditions
            </SectionTitle>
            <div className="table-scroll table-scroll--inline">
              <table className="data-table data-table--compact">
                <thead>
                  <tr>
                    <th scope="col">Condition</th>
                    <th scope="col">Value</th>
                    <th scope="col">Note</th>
                  </tr>
                </thead>
                <tbody>
                  {research.experimentalDesign.comparability.map((field) => (
                    <tr key={field.key}>
                      <td>{field.key}</td>
                      <td>{field.value ?? <span className="measurement--missing">N/A</span>}</td>
                      <td className="muted-text">{field.note ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <SectionTitle meta="0–100 scale · normalisation not defined">Evaluation Metrics</SectionTitle>
            <div className="card-grid card-grid--3">
              {research.metrics.map((metric) => (
                <article className="mini-card mini-card--metric" key={metric.id}>
                  <header>
                    <h4>{metric.label}</h4>
                    <Badge tone={metric.normalization ? 'accent' : 'neutral'}>{metric.normalization ? 'normalised' : 'N/A'}</Badge>
                  </header>
                  <p className="mini-card__candidates">{metric.candidates.join(' · ')}</p>
                  <p className="mini-card__unit">
                    {metric.unit} · <Measurement value={null} />
                  </p>
                </article>
              ))}
            </div>
          </section>
        )}

        {view === 'limitations' && (
          <section className="view__section" aria-label="Limitations">
            <SectionTitle meta={`${research.limitations.length} items`}>Limitations</SectionTitle>
            <ul className="limitation-list">
              {research.limitations.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>
        )}
      </div>

      <DocumentSheet
        open={doc === 'hypothesis'}
        onClose={() => setDoc(null)}
        title="Hypothesis — full document"
        eyebrow={research.id}
        relativePath={researchFilePath(bundle, research.hypothesis.markdown)}
      />
      <DocumentSheet
        open={doc === 'methodology'}
        onClose={() => setDoc(null)}
        title="Methodology — full document"
        eyebrow={research.id}
        relativePath={researchFilePath(bundle, research.methodology.markdown)}
      />
    </div>
  );
}
