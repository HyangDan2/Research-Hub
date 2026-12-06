import { useState } from 'react';
import type { Manifest } from '../domain/schema';
import { Overlay } from './Overlay';

/**
 * One-line footer (FIX-07). Revision, data date and benchmark status are not
 * printed as chrome; `↗` opens the build details for anyone who needs them.
 */
export function StatusBar({ manifest, benchmarkStatus }: { manifest?: Manifest; benchmarkStatus?: string }) {
  const [open, setOpen] = useState(false);
  const revision = manifest?.site.revision ?? 'R1.0.0-dev';
  const dataDate = manifest ? manifest.generatedAt.slice(0, 10) : '—';
  const pending = Boolean(benchmarkStatus && benchmarkStatus !== 'complete');

  return (
    <footer className="status-bar" data-region="footer">
      <p className="status-bar__slogan">{manifest?.site.slogan ?? 'Beyond Dimensions.'}</p>

      <p className="status-bar__meta">
        <span className="status-bar__revision">{revision}</span>
        <span className="status-bar__sep" aria-hidden="true">
          ·
        </span>
        <button
          type="button"
          className="status-bar__details"
          aria-label="Build details"
          aria-haspopup="dialog"
          onClick={() => setOpen(true)}
        >
          <span aria-hidden="true">↗</span>
        </button>
      </p>

      <Overlay open={open} onClose={() => setOpen(false)} label="Build details" className="build-sheet">
        <div className="sheet__head">
          <div>
            <p className="sheet__eyebrow">Build</p>
            <h2 className="sheet__title">Research Hub</h2>
          </div>
          <button className="overlay__close" type="button" onClick={() => setOpen(false)} aria-label="닫기">
            <span aria-hidden="true">×</span>
          </button>
        </div>
        <div className="sheet__body">
          <dl className="kv kv--1">
            <div className="kv__row">
              <dt>Revision</dt>
              <dd>
                <span className="kv__value">{revision}</span>
              </dd>
            </div>
            <div className="kv__row">
              <dt>Data snapshot</dt>
              <dd>
                <span className="kv__value">{dataDate}</span>
              </dd>
            </div>
            <div className="kv__row">
              <dt>Benchmark status</dt>
              <dd>
                <span className="kv__value">{benchmarkStatus ?? 'Pending'}</span>
                {pending && <span className="kv__note">측정된 실행이 없으며, 값은 N/A로 남습니다.</span>}
              </dd>
            </div>
            <div className="kv__row">
              <dt>Research status</dt>
              <dd>
                <span className="kv__value">Development complete · research verification pending</span>
              </dd>
            </div>
            <div className="kv__row">
              <dt>HD2Lab</dt>
              <dd>
                <a className="text-link" href={manifest?.site.hqUrl ?? 'https://hyangdan2.github.io/'} target="_blank" rel="noreferrer noopener">
                  hyangdan2.github.io ↗
                </a>
              </dd>
            </div>
          </dl>
        </div>
      </Overlay>
    </footer>
  );
}
