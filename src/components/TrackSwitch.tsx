import { NavLink } from 'react-router-dom';
import { Badge } from './Panel';
import { useDataset } from '../app/DataProvider';
import type { ResearchBundle } from '../domain/loadData';

/**
 * Track switcher (WO-CHAI-B01-PHASE3 §7).
 *
 * The hub publishes several research tracks from one manifest. This nav moves
 * between them inside a workspace that is scoped to a single track, and shows
 * planned tracks as disabled so "registered but never executed" stays visible
 * instead of disappearing from the list.
 *
 * `route` is the workspace path prefix, e.g. `/benchmarks` → `/benchmarks/R-004`.
 */
/**
 * `inline` renders the switcher inside an existing navigation row (Benchmarks, Roadmap)
 * so a workspace never gains a fourth grid row and squeezes its panels.
 */
export function TrackSwitch({
  route,
  label = 'Research tracks',
  inline = false,
}: {
  route: string;
  label?: string;
  inline?: boolean;
}) {
  const dataset = useDataset();
  const activeIds = new Set(dataset.bundles.map((bundle) => bundle.research.id));

  return (
    <nav className={`subnav subnav--tracks ${inline ? 'is-inline' : ''}`} aria-label={label}>
      {dataset.bundles.map((bundle: ResearchBundle) => (
        <NavLink
          key={bundle.research.id}
          to={`${route}/${bundle.research.id}`}
          className={({ isActive }) => `subnav__item ${isActive ? 'is-current' : ''}`}
        >
          {bundle.research.shortTitle}
          <span className="track-switch__count">{bundle.research.metrics.length} axes</span>
        </NavLink>
      ))}
      {dataset.manifest.planned
        .filter((item) => !activeIds.has(item.id))
        .map((item) => (
          <span key={item.id} className="subnav__item is-disabled" aria-disabled="true" title={item.note}>
            {item.shortTitle}
            <Badge tone="neutral">planned</Badge>
          </span>
        ))}
    </nav>
  );
}
