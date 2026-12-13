import { useRef, useState } from 'react';
import { missionTasks, parseMissionSnapshot, states, type MissionSnapshot, type MissionState } from './snapshot';
import './mission.css';

let sessionData: MissionSnapshot | undefined;
const pageSize = 10;
const formatDate = (iso: string) => new Intl.DateTimeFormat('ko-KR', {
  timeZone: 'Asia/Seoul', dateStyle: 'medium', timeStyle: 'short',
}).format(new Date(iso));

export function MissionWorkspace() {
  const [snapshot, setSnapshot] = useState(sessionData);
  const [state, setState] = useState<MissionState>('owner');
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(0);
  const [error, setError] = useState('');
  const request = useRef(0);
  const input = useRef<HTMLInputElement>(null);
  const tasks = missionTasks(snapshot, state, query);
  const last = Math.max(0, Math.ceil(tasks.length / pageSize) - 1);

  async function load(file?: File) {
    if (!file) return;
    const token = ++request.current;
    try {
      if (file.size > 1024 * 1024) throw new Error();
      const data = parseMissionSnapshot(await file.text());
      if (token !== request.current) return;
      sessionData = data;
      setSnapshot(data);
      setError('');
      setPage(0);
    } catch {
      if (token === request.current) setError('관제 스냅샷을 읽을 수 없습니다. 1MB 이하의 올바른 v1 JSON 파일인지 확인하세요.');
    }
  }

  function clear() {
    ++request.current;
    sessionData = undefined;
    setSnapshot(undefined);
    setError('');
    setQuery('');
    setPage(0);
  }

  return <section className="workspace mission" aria-labelledby="mission-title">
    <header className="mission__header">
      <div><p className="mission__eyebrow">CHATGPT MASTER SESSION</p><h1 id="mission-title">Development Mission Control</h1>
        <p>내가 결정할 일, 맡겨둔 일, 끝난 일을 한곳에서 봅니다.</p>
      </div>
      <div className="mission__controls">
        <input ref={input} type="file" accept=".json,application/json" hidden onChange={(event) => {
          const file = event.currentTarget.files?.[0];
          event.currentTarget.value = '';
          void load(file);
        }} />
        <button type="button" onClick={() => input.current?.click()}>스냅샷 불러오기</button>
        {snapshot && <button type="button" onClick={clear}>화면에서 지우기</button>}
      </div>
    </header>
    <p className="mission__notice" role="status">{snapshot ? `검토 기준: ${formatDate(snapshot.reviewedAt)} KST · 자동 동기화되지 않음` :
      '비공개 관제 JSON을 열면 이 탭에 표시됩니다. 서버에 올리지 않으며 새로고침하면 지워집니다.'}</p>
    {error && <p className="mission__error" role="alert">{error}</p>}
    <div className="mission__filters" aria-label="업무 보기">
      {(Object.keys(states) as MissionState[]).map((id) => <button key={id} type="button"
        aria-pressed={state === id} onClick={() => { setState(id); setPage(0); }}>
        {states[id]} {snapshot && missionTasks(snapshot, id, '').length}
      </button>)}
      {snapshot && <input type="search" aria-label="프로젝트·업무 검색" placeholder="프로젝트·업무 검색"
        value={query} onChange={(event) => { setQuery(event.target.value); setPage(0); }} />}
    </div>
    {snapshot && !tasks.length && <p className="mission__empty">이 보기에 해당하는 업무가 없습니다.</p>}
    <ul className="mission__list">
      {tasks.slice(page * pageSize, (page + 1) * pageSize).map((task) => <li key={task.id}>
        <article className="mission__card">
          <div className="mission__cardHead"><span>{task.project}</span><span className="mission__chip">{task.status}</span></div>
          <h2>{task.title}</h2>
          <p>{task.summary}</p>
          <dl>
            <div><dt>{task.state === 'archived' ? '담당' : '다음 담당'}</dt><dd>{task.assignee}</dd></div>
            <div><dt>{task.state === 'archived' ? '남긴 결과' : '다음 행동'}</dt><dd>{task.next}</dd></div>
          </dl>
          <footer><time dateTime={task.updatedAt}>{formatDate(task.updatedAt)} KST</time>
            <div>{task.links.map((link, i) => <a href={link.url} key={i} target="_blank" rel="noopener noreferrer">{link.label} ↗</a>)}</div>
          </footer>
        </article>
      </li>)}
    </ul>
    {last > 0 && <nav className="mission__controls" aria-label="업무 페이지">
      <button type="button" disabled={!page} onClick={() => setPage(page - 1)}>이전</button>
      <span>{page + 1} / {last + 1}</span>
      <button type="button" disabled={page >= last} onClick={() => setPage(page + 1)}>다음</button>
    </nav>}
  </section>;
}
