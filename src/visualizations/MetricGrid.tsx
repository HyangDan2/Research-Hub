import { Measurement } from '../components/Panel';
import type { ScorecardRow } from '../domain/scorecard';
import type { BenchmarkGroup } from '../domain/schema';

/**
 * Metric comparison as a grid that keeps every group column on screen.
 * A 4-column <table> with fixed widths needs ~600px; on a 390px phone the third
 * group was pushed out of view, so the same rows are laid out as a grid whose
 * columns are allowed to shrink to the value width (FIX-05.3 / QA-09).
 */
export function MetricGrid({ rows, groups }: { rows: ScorecardRow[]; groups: BenchmarkGroup[] }) {
  return (
    <div className="metric-grid" role="table" aria-label="Metric comparison across experimental groups">
      <div className="metric-grid__head" role="row">
        <span className="metric-grid__dim" role="columnheader">
          Dimension
        </span>
        {groups.map((group) => (
          <span key={group.id} className="metric-grid__col" role="columnheader">
            {group.label}
          </span>
        ))}
      </div>

      {rows.map((row) => (
        <div className="metric-grid__row" role="row" key={row.id}>
          <span className="metric-grid__dim" role="rowheader">
            <strong>{row.label}</strong>
            <em>
              {row.candidates.join(' · ')} · {row.unit}
            </em>
          </span>
          {groups.map((group) => (
            <span key={group.id} className="metric-grid__col" role="cell">
              <Measurement value={row.value} pending={row.normalizationDefined ? 'Pending' : 'N/A'} />
            </span>
          ))}
        </div>
      ))}
    </div>
  );
}
