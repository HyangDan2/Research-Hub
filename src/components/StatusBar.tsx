import type { Manifest } from '../domain/schema';
import { labelStatus } from '../domain/format';

/**
 * Single-line compact footer (WP-08): slogan on the left, revision/date/state
 * on the right, never wrapping into a second row that would eat workspace
 * height. The share button keeps its reserved corner.
 */
export function StatusBar({ manifest, benchmarkStatus }: { manifest?: Manifest; benchmarkStatus?: string }) {
  const revision = manifest?.site.revision ?? 'R1.0.0-dev';
  const dataDate = manifest ? manifest.generatedAt.slice(0, 10) : '—';
  const pending = Boolean(benchmarkStatus && benchmarkStatus !== 'complete');

  return (
    <footer className="status-bar" data-status-bar>
      <p className="status-bar__slogan">{manifest?.site.slogan ?? 'Beyond Dimensions.'}</p>
      <p className="status-bar__meta">
        <span className="status-bar__revision">{revision}</span>
        <span className="status-bar__sep" aria-hidden="true">
          ·
        </span>
        <span className="status-bar__date">Data {dataDate}</span>
        <span className="status-bar__sep status-bar__sep--date" aria-hidden="true">
          ·
        </span>
        <span className={pending ? 'status-bar__pending' : undefined}>Benchmarks {labelStatus(benchmarkStatus ?? 'pending')}</span>
      </p>
    </footer>
  );
}
