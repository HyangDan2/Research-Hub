import { useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { TrackSwitch } from '../../components/TrackSwitch';
import { Badge, Panel, SectionTitle } from '../../components/Panel';
import { WorkspaceHeader } from '../../components/WorkspaceHeader';
import { labelStatus } from '../../domain/format';
import { roadmapProgress } from '../../domain/scorecard';

export function RoadmapWorkspace() {
  const dataset = useDataset();
  const { researchId } = useParams();
  const bundle = (researchId ? dataset.bundleById.get(researchId) : dataset.bundles[0]) ?? dataset.bundles[0];
  const { research } = bundle;
  const progress = roadmapProgress(research);

  return (
    <div className="workspace workspace--roadmap">
      <WorkspaceHeader
        eyebrow={`${research.id} · Research lifecycle`}
        title="Roadmap"
        description="개발 완료와 연구 검증 완료를 별도 상태로 관리합니다. 문서가 준비된 것과 실험이 검증된 것은 다릅니다."
        badges={
          <>
            <Badge>
              Development {progress.developmentComplete}/{progress.total}
            </Badge>
            <Badge tone={progress.researchVerified > 0 ? 'ok' : 'neutral'}>
              Research verified {progress.researchVerified}/{progress.total}
            </Badge>
            <Badge tone="neutral">Current stage {progress.currentStage}</Badge>
          </>
        }
      />

      <div className="roadmap-legend">
        <TrackSwitch route="/roadmap" label="Roadmap tracks" inline />
        <span>
          <i className="legend-dot legend-dot--dev" aria-hidden="true" /> Development — 문서·구현이 준비됨
        </span>
        <span>
          <i className="legend-dot legend-dot--research" aria-hidden="true" /> Research — 실험과 검증이 완료됨
        </span>
      </div>

      <ol className="roadmap-grid">
        {research.roadmap.map((stage) => (
          <li key={stage.id} className={`roadmap-card roadmap-card--${stage.research}`}>
            <header className="roadmap-card__head">
              <span className="roadmap-card__index">{String(stage.stage).padStart(2, '0')}</span>
              <h2>{stage.title}</h2>
            </header>
            <div className="roadmap-card__states">
              <span className={`state-chip state-chip--${stage.development}`}>
                Development <strong>{labelStatus(stage.development)}</strong>
              </span>
              <span className={`state-chip state-chip--${stage.research}`}>
                Research <strong>{labelStatus(stage.research)}</strong>
              </span>
            </div>
            {stage.note ? (
              <p className="roadmap-card__note">{stage.note}</p>
            ) : (
              <p className="roadmap-card__note muted-text">기록된 비고가 없습니다.</p>
            )}
          </li>
        ))}
      </ol>

      <Panel className="roadmap-summary" eyebrow="Lifecycle summary" title="8 stages, two tracks">
        <div className="roadmap-summary__grid">
          <SectionTitle meta={`${progress.developmentComplete}/${progress.total}`}>Development complete</SectionTitle>
          <div className="progress">
            <span style={{ width: `${(progress.developmentComplete / progress.total) * 100}%` }} />
          </div>
          <SectionTitle meta={`${progress.researchVerified}/${progress.total}`}>Research verified</SectionTitle>
          <div className="progress progress--research">
            <span style={{ width: `${(progress.researchVerified / progress.total) * 100}%` }} />
          </div>
          <p className="muted-text">
            현재 상태는 연구 질문·가설·평가 축이 정의된 단계입니다. 실험 실행과 통계 검증은 아직 시작되지 않았습니다.
          </p>
        </div>
      </Panel>
    </div>
  );
}
