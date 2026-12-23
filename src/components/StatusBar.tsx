import { formatKst } from '../domain/format';
import type { BoardSite } from '../domain/schema';

/**
 * One-line compact footer: slogan on the left, revision / updated timestamp on
 * the right. The fixed share button keeps its corner via padding-right.
 */
export function StatusBar({ site, view }: { site?: BoardSite; view: string }) {
  return (
    <footer className="status-bar" data-status-bar>
      <p className="status-bar__slogan">Beyond Dimensions.</p>
      <p className="status-bar__meta">
        <span className="status-bar__view">{view}</span>
        <span className="status-bar__sep" aria-hidden="true">·</span>
        <span className="status-bar__revision">{site?.revision ?? 'R2.0.0'}</span>
        <span className="status-bar__sep status-bar__sep--date" aria-hidden="true">·</span>
        <span className="status-bar__date">Updated {site ? formatKst(site.updatedAt) : '—'}</span>
      </p>
    </footer>
  );
}
