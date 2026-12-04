import type { Manifest } from '../domain/schema';

export function StatusBar({ manifest, benchmarkStatus }: { manifest?: Manifest; benchmarkStatus?: string }) {
  const revision = manifest?.site.revision ?? 'R1.0.0-dev';
  const dataDate = manifest ? manifest.generatedAt.slice(0, 10) : '—';

  return (
    <footer className="status-bar">
      <p className="status-bar__slogan">{manifest?.site.slogan ?? 'Beyond Dimensions.'}</p>
      <p className="status-bar__meta">
        <span>{revision}</span>
        <span className="status-bar__sep" aria-hidden="true">
          ·
        </span>
        <span>Data {dataDate}</span>
        <span className="status-bar__sep" aria-hidden="true">
          ·
        </span>
        <span className={benchmarkStatus && benchmarkStatus !== 'complete' ? 'status-bar__pending' : undefined}>
          Benchmarks {benchmarkStatus ?? 'Pending'}
        </span>
      </p>
    </footer>
  );
}
