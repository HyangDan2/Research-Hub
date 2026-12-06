import { useCallback, useRef, useState, type PointerEvent } from 'react';
import { useDataset } from '../../app/DataProvider';
import { Modal } from '../../components/Modal';
import { WorkspaceHeader } from '../../components/WorkspaceHeader';
import { dataUrl, researchFilePath } from '../../domain/loadData';
import type { Architecture } from '../../../schemas/architecture.js';
import { EChart } from '../../visualizations/EChart';
import './architecture.css';

type Diagram = Architecture['diagrams'][number];
type Metric = Architecture['metrics'][number];
type Mode = Diagram['mode'];

const views = [
  ['system', 'System'], ['runtime', 'Runtime'], ['sequence', 'Sequence'], ['state', 'State'],
  ['deployment', 'Deployment'], ['diff', 'Change Diff'], ['metrics', 'Metrics'], ['history', 'History'],
] as const;
type View = (typeof views)[number][0];
const revisionKey = (entry: Architecture['changes'][number]) => entry.id + '/' + entry.revision;

function display(metric: Metric) {
  if (metric.value === null) return 'N/A';
  return metric.denominator ? `${metric.value} / ${metric.denominator}` : `${metric.value.toLocaleString()}${metric.unit ? ' ' + metric.unit : ''}`;
}

function DiagramViewer({ diagram, asset }: { diagram: Diagram; asset: (path: string) => string }) {
  const [zoom, setZoom] = useState(1);
  const pane = useRef<HTMLDivElement>(null);
  const drag = useRef<{ x: number; y: number; left: number; top: number } | null>(null);
  function start(event: PointerEvent<HTMLDivElement>) {
    if (event.pointerType !== 'mouse' || event.button !== 0 || !pane.current) return;
    drag.current = { x: event.clientX, y: event.clientY, left: pane.current.scrollLeft, top: pane.current.scrollTop };
    event.currentTarget.setPointerCapture(event.pointerId);
  }
  function move(event: PointerEvent<HTMLDivElement>) {
    if (!drag.current || !pane.current) return;
    pane.current.scrollTo(drag.current.left - event.clientX + drag.current.x, drag.current.top - event.clientY + drag.current.y);
  }
  return (
    <section className="architecture-panel" aria-label={diagram.title}>
      <div className="architecture-controls">
        <button type="button" className="button" onClick={() => setZoom((z) => Math.max(0.5, z - 0.25))} disabled={zoom <= 0.5} aria-label="축소">−</button>
        <button type="button" className="button" onClick={() => setZoom((z) => Math.min(4, z + 0.25))} disabled={zoom >= 4} aria-label="확대">+</button>
        <button type="button" className="button" onClick={() => { setZoom(1); pane.current?.scrollTo(0, 0); }}>Fit</button>
        <output aria-label="확대 배율">{Math.round(zoom * 100)}%</output>
        <a className="text-link" href={asset(diagram.source)} download>Mermaid</a>
        <a className="text-link" href={asset(diagram.svg)} download>SVG Export</a>
      </div>
      <div className="architecture-diagram" ref={pane} tabIndex={0} onPointerDown={start} onPointerMove={move}
        onPointerUp={() => { drag.current = null; }} onLostPointerCapture={() => { drag.current = null; }}>
        <img src={asset(diagram.svg)} alt={diagram.title} draggable={false} style={{ width: `${zoom * 100}%`, height: `${zoom * 100}%` }} />
      </div>
    </section>
  );
}

function ExecutionComparison({ metrics }: { metrics: Metric[] }) {
  const modes = ['B0', 'B1', 'R1_partial', 'closure_candidate'];
  const groups = [
    ['Goal Fulfillment', 'goal', '#8b6ce8'],
    ['Delivery proxy', 'user', '#35a995'],
  ];
  const option = {
    aria: { enabled: true },
    grid: { containLabel: true, left: 10, right: 10, top: 32, bottom: 10 },
    legend: { textStyle: { color: 'inherit' } },
    tooltip: { trigger: 'axis' as const },
    xAxis: { type: 'category' as const, data: ['C0', 'Existing LLM', 'R1', 'Closure candidate'] },
    yAxis: { type: 'value' as const, min: 0, max: 12, minInterval: 1 },
    series: groups.map(([name, key, color]) => ({
      name,
      type: 'bar' as const,
      itemStyle: { color },
      label: { show: true, position: 'top' as const },
      data: modes.map((mode) => metrics.find(({ id }) => id === mode + '-' + key)?.value ?? null),
    })),
  };
  return <EChart option={option} className="architecture-chart" ariaLabel="통제 실행 12개 과제 목표 충족 및 전달 대리지표" />;
}

function Control({ data, asset }: { data: Architecture; asset: (path: string) => string }) {
  const [view, setView] = useState<View>('system');
  const [diagramId, setDiagramId] = useState('');
  const [mode, setMode] = useState<Mode>('diff');
  const [revision, setRevision] = useState(revisionKey(data.changes[0]));
  const [highlight, setHighlight] = useState(true);
  const [selected, setSelected] = useState('');
  const close = useCallback(() => setSelected(''), []);
  const component = data.components.find(({ id }) => id === selected);
  const record = data.changes.find((change) => revisionKey(change) === revision) ?? data.changes[0];
  const diffMode = mode === 'diff' && !highlight ? 'current' : mode;
  const selectedSnapshot = diffMode === 'before' ? record.before : diffMode === 'target' ? record.target : record.after;
  const options = data.diagrams.filter((item) => view === 'diff' ? item.snapshot === selectedSnapshot && item.mode === diffMode && item.kind !== 'sequence' && item.kind !== 'state' && item.kind !== 'deployment' && (item.mode !== 'current' || item.kind === 'runtime') : item.kind === view && item.mode === 'current');
  const diagram = options.find(({ id }) => id === diagramId) ?? options[0];
  const latestPlanning = data.metrics.find((metric) => metric.id === 'closure-plan');
  const baselinePlanning = data.metrics.find((metric) => metric.id === 'planning');
  const cards = ['runtime', latestPlanning?.id ?? 'planning', 'goals'].flatMap((id) => data.metrics.filter((metric) => metric.id === id));
  return (
    <div className="workspace architecture">
      <WorkspaceHeader title="HDAI Architecture Control" badges={<><strong>{data.release}</strong><span>Desktop RC {data.desktop}</span></>} />
      <div className="architecture-cards">
        {cards.map((metric) => (
          <div className="architecture-card" key={metric.id}>
            <span>{metric.label}</span>
            <strong>{metric.group !== 'structure' && metric.denominator && metric.value !== null
              ? `${(metric.value * 100 / metric.denominator).toLocaleString(undefined, { maximumFractionDigits: 1 })}%` : display(metric)}</strong>
            <small>{metric.group === 'structure' ? '현재 / 목표' : metric.id === latestPlanning?.id && baselinePlanning
              ? `${display(metric)} · 이전 ${display(baselinePlanning)}` : `${display(metric)} · ${metric.group}`}</small>
          </div>
        ))}
      </div>
      <nav className="architecture-controls" aria-label="Architecture 보기">
        {views.map(([key, label]) => <button className="button" type="button" key={key} onClick={() => { setView(key); setDiagramId(''); }} aria-pressed={view === key}>{label}</button>)}
      </nav>
      {view === 'diff' && (
        <div className="architecture-controls">
          <label>Revision <select aria-label="Revision" value={revision} onChange={(event) => setRevision(event.target.value)}>{data.changes.map((item) => <option key={revisionKey(item)} value={revisionKey(item)}>{item.id} · {item.revision}</option>)}</select></label>
          {(['before', 'current', 'diff', 'target'] as const).map((item) => <button type="button" className="button" key={item} aria-pressed={mode === item} onClick={() => setMode(item)}>{item[0].toUpperCase() + item.slice(1)}</button>)}
          <label><input type="checkbox" checked={highlight} onChange={(event) => setHighlight(event.target.checked)} /> 변경 강조</label>
        </div>
      )}
      {diagram && (
        <>
          <div className="architecture-controls">
            {options.length > 1 && <label>Diagram <select aria-label="Diagram" value={diagram.id} onChange={(event) => setDiagramId(event.target.value)}>{options.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>}
            <label>Component <select aria-label="Component" value={selected} onChange={(event) => setSelected(event.target.value)}><option value="">구성요소 선택</option>{data.components.map((item) => <option key={item.id} value={item.id}>{item.id} · {item.name}</option>)}</select></label>
            <span>{diagram.mode === 'target' ? 'PENDING · 목표' : `${diagram.mode.toUpperCase()} · ${data.snapshots.find((item) => item.id === diagram.snapshot)?.code}`}</span>
          </div>
          <DiagramViewer key={diagram.id} diagram={diagram} asset={asset} />
        </>
      )}
      {view === 'metrics' && <section className="architecture-panel">
        <ExecutionComparison metrics={data.metrics} />
        <p>실제 모델 추론, 통제된 도구 실행, 전달 대리지표에는 서로 다른 평가 범위가 적용됩니다.</p>
        <table className="architecture-table"><thead><tr><th scope="col">평가군</th><th scope="col">지표</th><th scope="col">결과</th><th scope="col">근거</th></tr></thead>
          <tbody>{data.metrics.map((item) => <tr key={item.id}><td>{item.group}</td><th scope="row">{item.label}</th><td>{display(item)}</td><td>{data.evidence.find((entry) => entry.id === item.evidence)?.status.toUpperCase()}</td></tr>)}</tbody>
        </table>
        <p><a className="text-link" href="#/benchmarks/R-001">기존 Benchmark</a> · <a className="text-link" href="#/evidence/R-001">기존 Evidence</a></p>
      </section>}
      {view === 'history' && <section className="architecture-panel">
        {data.changes.map((entry) => <article key={entry.id + entry.revision}>
          <h2>{entry.id} · {entry.revision}</h2>
          <p>{entry.date} · {entry.status} · {data.snapshots.find(({ id }) => id === entry.before)?.code} → {entry.candidate ?? 'N/A'}</p>
          <ul>{entry.impacts.map((impact) => <li key={impact.component}><button className="text-link" type="button" onClick={() => setSelected(impact.component)}>{impact.component}</button> · {impact.type} · {impact.note}</li>)}</ul>
        </article>)}
        <h2>CTQ 및 Blockers</h2>
        <ul>{data.blockers.map((blocker) => <li key={blocker}>{blocker}</li>)}</ul>
        <h2>Repository SHA</h2>
        <ul>{Object.entries(data.repositories).map(([key, value]) => <li key={key}>{key} · <code>{value}</code></li>)}</ul>
      </section>}
      <Modal open={!!component} onClose={close} title={component?.name ?? 'Component'}>
        {component && <dl className="architecture-detail">
          <dt>ID</dt><dd>{component.id}</dd>
          <dt>책임</dt><dd>{component.responsibility}</dd>
          <dt>실행 역할</dt><dd>{component.role}</dd>
          <dt>State / Budget</dt><dd>{component.ownedState} · {component.ownedBudget}</dd>
          <dt>Source</dt><dd>{component.repository ?? 'External'} · <code>{component.path ?? 'N/A'}</code> · <code>{component.commit ?? 'N/A'}</code></dd>
          <dt>변경</dt><dd>{record.impacts.find((item) => item.component === component.id)?.type ?? 'UNCHANGED'} · {component.target}</dd>
          <dt>CTQ</dt><dd>{component.ctq.join(', ') || 'N/A'}</dd>
          <dt>Evidence</dt><dd>{data.evidence.find((item) => item.id === component.evidence)?.label} · <a className="text-link" href="#/evidence/R-001">Evidence Workspace</a></dd>
        </dl>}
      </Modal>
    </div>
  );
}

export function ArchitectureWorkspace() {
  const dataset = useDataset();
  const bundle = dataset.bundleById.get('R-001');
  if (!bundle?.architecture) return <div className="workspace"><WorkspaceHeader title="HDAI Architecture Control" /><p>Architecture 데이터 없음</p></div>;
  return <Control data={bundle.architecture} asset={(path) => dataUrl(dataset.baseUrl, researchFilePath(bundle, path))} />;
}
