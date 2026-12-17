import { useEffect, useMemo } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { Badge, Panel, SectionTitle } from '../../components/Panel';
import { WorkspaceLayout } from '../../components/WorkspaceLayout';
import { labelStatus } from '../../domain/format';
import { roadmapProgress } from '../../domain/scorecard';
import { sortLatestFirst, updatedLabel } from '../../lib/collection';

export function RoadmapWorkspace() {
  const dataset = useDataset();
  const navigate = useNavigate();
  const { researchId } = useParams();
  const orderedBundles = useMemo(
    () => sortLatestFirst(dataset.bundles, (entry) => entry.research.updatedAt, (entry) => entry.research.id),
    [dataset.bundles],
  );
  const bundle = (researchId ? dataset.bundleById.get(researchId) : orderedBundles[0]) ?? orderedBundles[0];

  useEffect(() => {
    if (!researchId && orderedBundles[0]) navigate(`/roadmap/${orderedBundles[0].research.id}`, { replace: true });
  }, [researchId, orderedBundles, navigate]);
  const { research } = bundle;
  const progress = roadmapProgress(research);

  return (
    <WorkspaceLayout
      className="workspace--roadmap"
      list={{
        title: 'Roadmap',
        collection: 'roadmap-tracks',
        activeId: research.id,
        items: dataset.bundles.map((entry) => ({
          id: entry.research.id,
          label: entry.research.shortTitle,
          meta: entry.research.title,
          to: `/roadmap/${entry.research.id}`,
          updatedAt: entry.research.updatedAt,
          badge: <Badge tone="accent">{labelStatus(entry.research.status)}</Badge>,
        })),
        footer: <p className="context-note">단계 순서는 고정입니다 — 최신순 정렬 대상이 아닙니다.</p>,
      }}
      eyebrow={`${research.id} · Research lifecycle`}
      classification={`${research.id} · Research lifecycle`}
      title="Roadmap"
      updated={updatedLabel(research.updatedAt)}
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
      description="개발 완료와 연구 검증 완료를 별도 상태로 관리합니다. 문서가 준비된 것과 실험이 검증된 것은 다릅니다."
      meta={[
        { key: 'Research', value: research.id },
        { key: 'Development', value: `${progress.developmentComplete}/${progress.total} stages` },
        { key: 'Research verified', value: `${progress.researchVerified}/${progress.total} stages` },
        { key: 'Current stage', value: progress.currentStage },
        { key: 'Updated', value: updatedLabel(research.updatedAt) },
      ]}
    >
      <div className="roadmap-board">
        <div className="roadmap-legend">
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
              Development는 문서·구현이 준비된 단계, Research는 실험과 검증이 끝난 단계입니다. 검증 근거가 없는
              단계는 Pending으로 남깁니다.
            </p>
          </div>
        </Panel>
      </div>
    </WorkspaceLayout>
  );
}
