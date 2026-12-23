import { Link } from 'react-router-dom';
import { useDataset } from '../../app/DataProvider';
import { docPath } from '../../app/navigation';
import { formatDay, formatKst } from '../../domain/format';
import { stepStates } from '../../domain/schema';

/**
 * 진행현황판 (default route `/`): three project cards, one summary table and
 * the recent milestone rail — public-safe Korean summaries only.
 */
export function ProgressBoard() {
  const { board } = useDataset();
  const projectsById = new Map(board.projects.map((project) => [project.id, project]));

  return (
    <div className="board-view">
      <div className="board-scroll">
        <div className="board-inner">
          <header className="board-head">
            <div className="board-head__text">
              <p className="eyebrow">
                <span className="eyebrow-dot" aria-hidden="true" />
                HD2Lab Progress Board
              </p>
              <h1>{board.site.title}</h1>
              <p className="board-lede">{board.site.description}</p>
            </div>
            <div className="board-head__meta">
              <span className="board-updated">
                마지막 갱신 <strong>{formatKst(board.site.updatedAt)}</strong>
              </span>
              <Link className="button button-primary" to="/docs">
                문서함 열기 <span aria-hidden="true">→</span>
              </Link>
            </div>
          </header>

          <section className="board-projects" aria-label="프로젝트 현황">
            {board.projects.map((project) => {
              const states = stepStates(board.steps.length, project.stage);
              return (
                <article key={project.id} className={`project-card project-card--${project.id}`} data-project={project.id}>
                  <div className="project-card__top">
                    <span className="project-code">{project.name}</span>
                    <span className={`status-badge status-badge--${project.status}`}>{project.statusLabel}</span>
                  </div>
                  <div className="project-card__title">
                    <h2>{project.name}</h2>
                    <p className="project-card__tagline">{project.tagline}</p>
                  </div>
                  <p className="project-card__desc">{project.description}</p>

                  <div className="stage-block">
                    <div className="stage-block__row">
                      <span className="field-label">현재 단계</span>
                      <strong className="stage-block__label">{project.stageLabel}</strong>
                    </div>
                    <ol className="steps" aria-label={`${project.name} 단계 타임라인`}>
                      {board.steps.map((step, index) => {
                        const state = states[index];
                        return (
                          <li
                            key={step}
                            className={`step step--${state}`}
                            data-step-state={state}
                            aria-current={state === 'active' ? 'step' : undefined}
                          >
                            <span className="step__dot" aria-hidden="true">
                              {state === 'done' ? '✓' : null}
                            </span>
                            <span className="step__label">{step}</span>
                          </li>
                        );
                      })}
                    </ol>
                  </div>

                  <div className="blockers">
                    <p className="field-label">확인 필요 · 막힌 점</p>
                    <ul className="blocker-list">
                      {project.blockers.map((blocker) => (
                        <li key={blocker}>{blocker}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="project-card__foot">
                    <span className="project-updated">
                      갱신 {formatDay(project.updatedAt)} · {project.updatedNote}
                    </span>
                    <Link className="text-link" to={docPath(project.docId)}>
                      문서 보기 <span aria-hidden="true">→</span>
                    </Link>
                  </div>
                </article>
              );
            })}
          </section>

          <section className="board-section" aria-labelledby="summary-title">
            <div className="section-head">
              <h2 id="summary-title">통합 현황표</h2>
              <p>세 제품의 단계·진척·대기·다음 단계를 한눈에 비교합니다.</p>
            </div>
            <div className="summary-table-wrap">
              <table className="summary-table">
                <thead>
                  <tr>
                    <th scope="col">프로젝트</th>
                    <th scope="col">현재 단계</th>
                    <th scope="col">최근 진척</th>
                    <th scope="col">막힌 점 · 대기</th>
                    <th scope="col">다음 단계</th>
                  </tr>
                </thead>
                <tbody>
                  {board.summary.map((row) => {
                    const project = projectsById.get(row.projectId);
                    return (
                      <tr key={row.projectId} data-summary-project={row.projectId}>
                        <td data-label="프로젝트">
                          <span className={`proj-tag proj-tag--${row.projectId}`}>{project?.name ?? row.projectId}</span>
                        </td>
                        <td data-label="현재 단계">
                          <strong>{row.stage}</strong>
                        </td>
                        <td data-label="최근 진척">{row.recent}</td>
                        <td data-label="막힌 점 · 대기">{row.blocked}</td>
                        <td data-label="다음 단계">{row.next}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section className="board-section" aria-labelledby="milestone-title">
            <div className="section-head">
              <h2 id="milestone-title">최근 마일스톤</h2>
              <p>최신 순으로 정리한 공개 기록입니다.</p>
            </div>
            <ol className="milestone-list">
              {board.milestones.map((milestone, index) => (
                <li key={`${milestone.date}-${milestone.projectId}-${index}`} className={`milestone milestone--${milestone.projectId}`}>
                  <time className="milestone__date" dateTime={milestone.date}>
                    {formatDay(milestone.date)}
                  </time>
                  <span className="milestone__dot" aria-hidden="true" />
                  <div className="milestone__body">
                    <div className="milestone__head">
                      <span className={`proj-tag proj-tag--${milestone.projectId}`}>
                        {projectsById.get(milestone.projectId)?.name ?? milestone.projectId}
                      </span>
                      <h3>{milestone.title}</h3>
                    </div>
                    <p>{milestone.detail}</p>
                  </div>
                </li>
              ))}
            </ol>
          </section>

          <footer className="board-notes">
            <ul>
              {board.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </footer>
        </div>
      </div>
    </div>
  );
}
