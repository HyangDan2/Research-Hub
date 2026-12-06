import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { ContextBar, ContextDetails } from '../../components/ContextBar';
import { Badge, Panel, SectionTitle } from '../../components/Panel';
import { labelStatus } from '../../domain/format';
import { roadmapProgress } from '../../domain/scorecard';

export function RoadmapWorkspace() {
  const dataset = useDataset();
  const bundle = dataset.bundles[0];
  const { research } = bundle;
  const progress = roadmapProgress(research);
  const [selectedStage, setSelectedStage] = useState(progress.currentStage);
  const stage = research.roadmap.find((item) => item.stage === selectedStage) ?? research.roadmap[0];

  return (
    <div className="workspace workspace--app workspace--plain" data-workspace="roadmap">
      <ContextBar
        title="Roadmap"
        id={research.id}
        status={`Stage ${progress.currentStage}/${progress.total}`}
        statusTone="accent"
        details={
          <ContextDetails
            items={[
              { key: 'Research', value: research.title, note: research.subtitle },
              { key: 'Development complete', value: `${progress.developmentComplete}/${progress.total} stages` },
              {
                key: 'Research verified',
                value: `${progress.researchVerified}/${progress.total} stages`,
                note: '문서가 준비된 것과 실험이 검증된 것은 다릅니다.',
              },
              { key: 'Current stage', value: `${progress.currentStage}. ${research.roadmap[progress.currentStage - 1]?.title ?? '—'}` },
            ]}
          >
            <SectionTitle meta={`${research.roadmap.length} stages`}>Lifecycle</SectionTitle>
            <ul className="timeline-list">
              {research.roadmap.map((item) => (
                <li key={item.id}>
                  <button type="button" className="program-link" onClick={() => setSelectedStage(item.stage)}>
                    <span className="program-link__id">{String(item.stage).padStart(2, '0')}</span>
                    <span className="program-link__title">{item.title}</span>
                    <Badge tone={item.research === 'verified' ? 'ok' : item.development === 'complete' ? 'accent' : 'neutral'}>
                      {labelStatus(item.development)}
                    </Badge>
                  </button>
                </li>
              ))}
            </ul>
          </ContextDetails>
        }
      />

      <div className="roadmap" data-region="workspace-body">
        <ol className="timeline" aria-label="Research lifecycle timeline">
          {research.roadmap.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                className={`timeline__node ${item.stage === stage.stage ? 'is-current' : ''} timeline__node--${item.research}`}
                aria-pressed={item.stage === stage.stage}
                onClick={() => setSelectedStage(item.stage)}
              >
                <span className="timeline__index">{String(item.stage).padStart(2, '0')}</span>
                <span className="timeline__title">{item.title}</span>
                <span className="timeline__states">
                  <span className={`state-dot state-dot--${item.development}`} title={`Development ${labelStatus(item.development)}`} />
                  <span className={`state-dot state-dot--${item.research}`} title={`Research ${labelStatus(item.research)}`} />
                </span>
              </button>
            </li>
          ))}
        </ol>

        <Panel
          className="stage-panel"
          eyebrow={`Stage ${String(stage.stage).padStart(2, '0')}`}
          title={stage.title}
          actions={
            <Badge tone={stage.research === 'verified' ? 'ok' : 'neutral'}>
              Research {labelStatus(stage.research)}
            </Badge>
          }
          footer={
            <div className="stage-panel__foot">
              <Link className="text-link" to={`/research/${research.id}`}>
                Research detail →
              </Link>
              <Link className="text-link" to={`/benchmarks/${research.id}`}>
                Benchmarks →
              </Link>
            </div>
          }
        >
          <div className="stage-panel__body">
            <div className="stage-panel__states">
              <span className={`state-chip state-chip--${stage.development}`}>
                Development <strong>{labelStatus(stage.development)}</strong>
              </span>
              <span className={`state-chip state-chip--${stage.research}`}>
                Research <strong>{labelStatus(stage.research)}</strong>
              </span>
            </div>
            <p className="stage-panel__note">{stage.note ?? '기록된 비고가 없습니다.'}</p>
            <div className="stage-panel__progress">
              <SectionTitle meta={`${progress.developmentComplete}/${progress.total}`}>Development complete</SectionTitle>
              <div className="progress" role="img" aria-label={`Development ${progress.developmentComplete} of ${progress.total} stages`}>
                <span style={{ width: `${(progress.developmentComplete / progress.total) * 100}%` }} />
              </div>
              <SectionTitle meta={`${progress.researchVerified}/${progress.total}`}>Research verified</SectionTitle>
              <div
                className="progress progress--research"
                role="img"
                aria-label={`Research verified ${progress.researchVerified} of ${progress.total} stages`}
              >
                <span style={{ width: `${(progress.researchVerified / progress.total) * 100}%` }} />
              </div>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  );
}
