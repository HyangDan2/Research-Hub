import { useMemo } from 'react';
import { useChartPalette } from '../app/theme';
import { radarSeries } from '../domain/scorecard';
import type { BenchmarkDataset, BenchmarkGroup, ResearchDocument } from '../domain/schema';
import { EChart } from './EChart';
import { radarOption, seriesColor } from './options';

const RINGS = [0.2, 0.4, 0.6, 0.8, 1];

/** Point on the hexagon, in percent of the square canvas. */
function point(index: number, ratio: number): [number, number] {
  const angle = -Math.PI / 2 + (Math.PI * 2 * index) / 6;
  return [50 + Math.cos(angle) * 38 * ratio, 50 + Math.sin(angle) * 38 * ratio];
}

/**
 * An empty radar grid is drawn explicitly so "measured nothing yet" is a legible
 * state rather than a blank box. No polygon, no data marker and no centre dot is
 * ever drawn: a centre marker reads as a 0 score, which the data does not carry
 * (FIX-08 / BENCH-03).
 *
 * The grid is geometry only; axis names and scale ticks are HTML text with a
 * fixed size, so they stay readable when the chart is 200px wide on a phone or
 * 700px wide on a desktop instead of scaling with the drawing.
 */
function EmptyRadarGrid({ labels }: { labels: string[] }) {
  const count = Math.max(labels.length, 3);
  const ringPoints = (ratio: number) =>
    Array.from({ length: count }, (_, index) => point(index, ratio).map((value) => value.toFixed(2)).join(',')).join(' ');

  return (
    <div className="radar-canvas">
      <svg className="radar__grid" viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="Intelligence radar — 축만 표시, 측정값 없음">
        {RINGS.map((ratio) => (
          <polygon key={ratio} points={ringPoints(ratio)} fill="none" style={{ stroke: 'var(--line-soft)' }} strokeWidth={0.35} />
        ))}
        {Array.from({ length: count }, (_, index) => {
          const [x, y] = point(index, 1);
          return <line key={`axis-${index}`} x1={50} y1={50} x2={x} y2={y} style={{ stroke: 'var(--border)' }} strokeWidth={0.35} />;
        })}
      </svg>

      {[20, 40, 60, 80, 100].map((tick, index) => (
        <span key={tick} className="radar-canvas__tick" style={{ top: `${50 - 38 * RINGS[index]}%` }}>
          {tick}
        </span>
      ))}

      {labels.map((label, index) => {
        const [x, y] = point(index, 1.16);
        const angle = -Math.PI / 2 + (Math.PI * 2 * index) / 6;
        const cosine = Math.cos(angle);
        const anchor = Math.abs(cosine) < 0.2 ? 'middle' : cosine > 0 ? 'start' : 'end';
        return (
          <span key={label} className={`radar-canvas__label radar-canvas__label--${anchor}`} style={{ left: `${x}%`, top: `${y}%` }}>
            {label}
          </span>
        );
      })}
    </div>
  );
}

export function GroupLegendSwatch({ group, color }: { group: BenchmarkGroup; color: string }) {
  const dash = group.lineStyle === 'dashed' ? '5 3' : group.lineStyle === 'dotted' ? '1.5 3' : undefined;
  return (
    <svg width="24" height="12" aria-hidden="true" focusable="false">
      <line x1="1" y1="6" x2="23" y2="6" stroke={color} strokeWidth="2" strokeDasharray={dash} />
      {group.marker === 'circle' && <circle cx="12" cy="6" r="3.2" fill={color} />}
      {group.marker === 'triangle' && <polygon points="12,2 15.4,9.5 8.6,9.5" fill={color} />}
      {group.marker === 'diamond' && <polygon points="12,1.6 16.4,6 12,10.4 7.6,6" fill={color} />}
      {group.marker === 'rect' && <rect x="8.8" y="2.6" width="6.4" height="6.4" fill={color} />}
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
          <EChart option={option} ariaLabel="HDAI Intelligence radar — measured dimensions" className="radar__chart" />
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
