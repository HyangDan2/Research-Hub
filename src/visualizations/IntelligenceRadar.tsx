import { useMemo } from 'react';
import { useChartPalette } from '../app/theme';
import { radarSeries } from '../domain/scorecard';
import type { BenchmarkDataset, BenchmarkGroup, ResearchDocument } from '../domain/schema';
import { EChart } from './EChart';
import { radarOption, seriesColor } from './options';

const SIZE = 320;
const CX = 160;
const CY = 136;
const R = 100;

function polar(index: number, ratio: number, axes = 6): [number, number] {
  const angle = -Math.PI / 2 + (Math.PI * 2 * index) / axes;
  return [CX + Math.cos(angle) * R * ratio, CY + Math.sin(angle) * R * ratio];
}

/**
 * An empty radar grid is drawn explicitly so "measured nothing yet" is a
 * legible state rather than a blank box. No polygon is ever drawn from missing
 * values (BENCH-03 / QA-12).
 */
function EmptyRadarGrid({ labels }: { labels: string[] }) {
  const rings = [0.2, 0.4, 0.6, 0.8, 1];
  const axisStyle = { stroke: 'var(--border)' } as const;
  const ringStyle = { stroke: 'var(--line-soft)' } as const;
  const labelStyle = { fill: 'var(--muted)', fontSize: 10.5 } as const;

  return (
    <svg className="radar__grid" viewBox={`0 0 ${SIZE} 280`} role="img" aria-label="Intelligence radar — 축만 표시, 측정값 없음">
      {rings.map((ratio) => (
        <polygon
          key={ratio}
          points={labels.map((_, index) => polar(index, ratio, labels.length).join(',')).join(' ')}
          fill="none"
          style={ringStyle}
          strokeWidth={1}
        />
      ))}
      {labels.map((label, index) => {
        const [x, y] = polar(index, 1, labels.length);
        return <line key={`axis-${label}`} x1={CX} y1={CY} x2={x} y2={y} style={axisStyle} strokeWidth={1} />;
      })}
      {[20, 40, 60, 80, 100].map((tick, index) => (
        <text key={tick} x={CX + 7} y={CY - R * ((index + 1) / 5) + 3} style={labelStyle}>
          {tick}
        </text>
      ))}
      {labels.map((label, index) => {
        const [x, y] = polar(index, 1.17, labels.length);
        const angle = -Math.PI / 2 + (Math.PI * 2 * index) / labels.length;
        const cosine = Math.cos(angle);
        const anchor = Math.abs(cosine) < 0.2 ? 'middle' : cosine > 0 ? 'start' : 'end';
        return (
          <text key={label} x={x} y={y + 3} textAnchor={anchor} style={{ ...labelStyle, fontSize: 11 }}>
            {label}
          </text>
        );
      })}
      <circle cx={CX} cy={CY} r={2} style={{ fill: 'var(--accent)' }} />
    </svg>
  );
}

export function GroupLegendSwatch({ group, color }: { group: BenchmarkGroup; color: string }) {
  const dash = group.lineStyle === 'dashed' ? '5 3' : group.lineStyle === 'dotted' ? '1.5 3' : undefined;
  return (
    <svg width="26" height="12" aria-hidden="true" focusable="false">
      <line x1="1" y1="6" x2="25" y2="6" stroke={color} strokeWidth="2" strokeDasharray={dash} />
      {group.marker === 'circle' && <circle cx="13" cy="6" r="3.2" fill={color} />}
      {group.marker === 'triangle' && <polygon points="13,2 16.4,9.5 9.6,9.5" fill={color} />}
      {group.marker === 'diamond' && <polygon points="13,1.6 17.4,6 13,10.4 8.6,6" fill={color} />}
      {group.marker === 'rect' && <rect x="9.8" y="2.6" width="6.4" height="6.4" fill={color} />}
    </svg>
  );
}

export function IntelligenceRadar({ research, benchmark }: { research: ResearchDocument; benchmark: BenchmarkDataset }) {
  const palette = useChartPalette();
  const series = useMemo(() => radarSeries(research, benchmark), [research, benchmark]);
  const option = useMemo(() => radarOption(research, benchmark, series, palette), [research, benchmark, series, palette]);

  return (
    <div className="radar">
      <div className="radar__plot">
        {series.length === 0 ? (
          <EmptyRadarGrid labels={research.metrics.map((metric) => metric.label)} />

        ) : (
          <EChart
            option={option}
            ariaLabel={`${research.shortTitle} Intelligence radar — measured dimensions`}
            className="radar__chart"
          />
        )}
      </div>
      <ul className="legend" aria-label="Experimental groups">
        {benchmark.groups.map((group, index) => (
          <li key={group.id} className="legend__item">
            <GroupLegendSwatch group={group} color={seriesColor(palette, index)} />
            <span className="legend__label">{group.label}</span>
            <span className={`legend__value ${series.some((entry) => entry.groupId === group.id) ? '' : 'is-missing'}`}>
              {series.some((entry) => entry.groupId === group.id) ? 'measured' : 'N/A'}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
