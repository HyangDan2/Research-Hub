import { useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { ContextPanel } from '../../components/ContextPanel';
import { MarkdownView } from '../../components/MarkdownView';
import { Modal } from '../../components/Modal';
import { Badge, Panel, SectionTitle } from '../../components/Panel';
import { WorkspaceHeader } from '../../components/WorkspaceHeader';
import { formatDate, labelStatus } from '../../domain/format';
import { researchFilePath } from '../../domain/loadData';
import { roadmapProgress, unmeasuredConditionCount } from '../../domain/scorecard';
import type { ResearchBundle } from '../../domain/loadData';

const SECTIONS = [
  { id: 'question', label: 'Question' },
  { id: 'hypothesis', label: 'Hypothesis' },
  { id: 'architecture', label: 'Architecture' },
  { id: 'methodology', label: 'Methodology' },
  { id: 'design', label: 'Experimental design' },
  { id: 'metrics', label: 'Metrics' },
  { id: 'limitations', label: 'Limitations' },
  { id: 'status', label: 'Status' },
];

export function ResearchWorkspace() {
  const dataset = useDataset();
  const { researchId } = useParams();
  const [conditionsOpen, setConditionsOpen] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  const bundle = (researchId ? dataset.bundleById.get(researchId) : dataset.bundles[0]) as ResearchBundle | undefined;

  if (!bundle) {
    return (
      <div className="workspace">
        <Panel title="Research not found">
          <p className="muted-text">
            <code>{researchId}</code> 연구는 공개 데이터에 없습니다.
          </p>
          <Link className="text-link" to="/research">
            ← Research 목록으로
          </Link>
        </Panel>
      </div>
    );
  }

  const { research } = bundle;
  const progress = roadmapProgress(research);
  const openConditions = unmeasuredConditionCount(research);

  const jump = (id: string) => {
    const target = scrollRef.current?.querySelector<HTMLElement>(`#section-${id}`);
    target?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <div className="workspace workspace--split">
      <ContextPanel
        title="Research"
        activeId={research.id}
        items={[
          ...dataset.bundles.map((entry) => ({
            id: entry.research.id,
            label: entry.research.shortTitle,
            meta: entry.research.title,
            to: `/research/${entry.research.id}`,
            badge: <Badge tone="accent">{labelStatus(entry.research.status)}</Badge>,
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
          <p className="context-note">
            Statelia와 LUMINÉA는 데이터 구조만 준비된 미착수 연구입니다. 실험·측정 결과가 없습니다.
          </p>
        }
      />

      <div className="workspace-main workspace-main--three">
        <WorkspaceHeader
          eyebrow={`${research.id} · Research project`}
          title={research.title}
          description={research.subtitle}
          badges={
            <>
              <Badge tone="accent">{labelStatus(research.status)}</Badge>
              <Badge>{research.phase}</Badge>
              <Badge>{research.metrics.length} axes</Badge>
              <Badge tone="neutral">Benchmark pending</Badge>
            </>
          }
          actions={
            <Link className="button button--ghost" to={`/benchmarks/${research.id}`}>
              Benchmarks →
            </Link>
          }
        />

        <nav className="section-nav" aria-label="Research sections">
          {SECTIONS.map((section) => (
            <button key={section.id} type="button" className="section-nav__item" onClick={() => jump(section.id)}>
              {section.label}
            </button>
          ))}
        </nav>

        <div className="detail-scroll" ref={scrollRef}>
          <section className="detail-section" id="section-question">
            <SectionTitle meta="Primary research question">Research Question</SectionTitle>
            <blockquote className="question-quote question-quote--large">{research.question}</blockquote>
            <p className="muted-text">{research.summary}</p>
          </section>

          <section className="detail-section" id="section-hypothesis">
            <SectionTitle meta="Not validated">Hypothesis</SectionTitle>
            <p className="lead-statement">{research.hypothesis.statement}</p>
            <details className="inline-details">
              <summary>가설 문서 전체 보기 (Markdown)</summary>
              <div className="inline-details__body">
                <MarkdownView relativePath={researchFilePath(bundle, research.hypothesis.markdown)} />
              </div>
            </details>
          </section>

          <section className="detail-section" id="section-architecture">
            <SectionTitle meta={`${research.architecture.length} components · design level`}>Architecture</SectionTitle>
            <div className="card-grid card-grid--3">
              {research.architecture.map((component) => (
                <article className="mini-card" key={component.id}>
                  <header>
                    <span className="mini-card__id">{component.id}</span>
                    <Badge tone="neutral">{component.status}</Badge>
                  </header>
                  <h4>{component.name}</h4>
                  <p>{component.responsibility}</p>
                </article>
              ))}
            </div>
          </section>

          <section className="detail-section" id="section-methodology">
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
            <details className="inline-details">
              <summary>방법론 문서 전체 보기 (Markdown)</summary>
              <div className="inline-details__body">
                <MarkdownView relativePath={researchFilePath(bundle, research.methodology.markdown)} />
              </div>
            </details>
          </section>

          <section className="detail-section" id="section-design">
            <SectionTitle
              meta={`${openConditions} of ${research.experimentalDesign.comparability.length} conditions unset`}
            >
              Experimental Design
            </SectionTitle>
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
            <button type="button" className="button button--ghost" onClick={() => setConditionsOpen(true)}>
              Comparability conditions ({research.experimentalDesign.comparability.length}) →
            </button>
          </section>

          <section className="detail-section" id="section-metrics">
            <SectionTitle meta="0–100 scale · normalisation not defined">Evaluation Metrics</SectionTitle>
            <div className="card-grid card-grid--3">
              {research.metrics.map((metric) => (
                <article className="mini-card mini-card--metric" key={metric.id}>
                  <header>
                    <h4>{metric.label}</h4>
                    <Badge tone={metric.normalization ? 'accent' : 'neutral'}>
                      {metric.normalization ? 'normalised' : 'N/A'}
                    </Badge>
                  </header>
                  <p className="mini-card__candidates">{metric.candidates.join(' · ')}</p>
                  <p className="mini-card__unit">{metric.unit}</p>
                </article>
              ))}
            </div>
          </section>

          <section className="detail-section" id="section-limitations">
            <SectionTitle meta={`${research.limitations.length} items`}>Limitations</SectionTitle>
            <ul className="limitation-list">
              {research.limitations.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>

          <section className="detail-section" id="section-status">
            <SectionTitle meta={`Updated ${formatDate(research.updatedAt)}`}>Current Status</SectionTitle>
            <dl className="status-grid status-grid--wide">
              <div>
                <dt>Phase</dt>
                <dd>{research.phase}</dd>
              </div>
              <div>
                <dt>Research status</dt>
                <dd>{labelStatus(research.status)}</dd>
              </div>
              <div>
                <dt>Development complete</dt>
                <dd>
                  {progress.developmentComplete}/{progress.total} stages
                </dd>
              </div>
              <div>
                <dt>Research verified</dt>
                <dd>
                  {progress.researchVerified}/{progress.total} stages
                </dd>
              </div>
            </dl>
            <ol className="stage-dots" aria-label="Roadmap stages">
              {research.roadmap.map((stage) => (
                <li
                  key={stage.id}
                  className={`stage-dot stage-dot--dev-${stage.development} stage-dot--research-${stage.research}`}
                  title={`${stage.stage}. ${stage.title} — development: ${stage.development}, research: ${stage.research}`}
                >
                  <span>{stage.stage}</span>
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>

      <Modal open={conditionsOpen} title="Comparability conditions" onClose={() => setConditionsOpen(false)}>
        <p className="muted-text">
          모든 Run은 이 조건을 기록해야 합니다. 값이 <code>null</code>인 항목은 아직 확정되지 않았으며, "같은 조건"으로
          간주하지 않습니다.
        </p>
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
        <dl className="status-grid status-grid--wide">
          <div>
            <dt>Trials per condition</dt>
            <dd>{research.experimentalDesign.trialsPerCondition ?? 'N/A'}</dd>
          </div>
          <div>
            <dt>Seed policy</dt>
            <dd>{research.experimentalDesign.seedPolicy}</dd>
          </div>
          <div>
            <dt>Evaluator</dt>
            <dd>{research.experimentalDesign.evaluator}</dd>
          </div>
        </dl>
      </Modal>
    </div>
  );
}
