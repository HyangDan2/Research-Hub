import { useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Overlay } from './Overlay';

/**
 * Compact context bar — the only workspace header (FIX-02/FIX-03).
 *
 * One row: `Title | ID · Phase · Primary status | ⓘ`. The long research title,
 * the description and every secondary badge live behind `ⓘ` in the Context
 * Details sheet, so the header can never grow with the amount of metadata.
 */
export function ContextBar({
  title,
  id,
  phase,
  status,
  statusTone = 'neutral',
  back,
  details,
  detailsTitle = 'Context details',
}: {
  title: string;
  id?: string;
  phase?: string;
  status?: string;
  statusTone?: 'neutral' | 'accent' | 'ok' | 'warn' | 'danger';
  back?: { to: string; label: string };
  details?: ReactNode;
  detailsTitle?: string;
}) {
  const [open, setOpen] = useState(false);
  const hasDetails = Boolean(details);

  return (
    <div className="context-bar" data-region="context-bar">
      {back && (
        <Link className="context-bar__back" to={back.to} aria-label={`${back.label} 목록으로`}>
          <span aria-hidden="true">←</span>
          <span className="context-bar__back-label">{back.label}</span>
        </Link>
      )}

      <h1 className="context-bar__title" title={title}>
        {title}
      </h1>

      <div className="context-bar__meta">
        {id && <span className="context-bar__id">{id}</span>}
        {phase && (
          <>
            <span className="context-bar__dot" aria-hidden="true">
              ·
            </span>
            <span className="context-bar__phase">{phase}</span>
          </>
        )}
        {status && (
          <>
            <span className="context-bar__dot" aria-hidden="true">
              ·
            </span>
            <span className={`badge badge--${statusTone} context-bar__status`}>{status}</span>
          </>
        )}
        {hasDetails && (
          <button
            type="button"
            className="icon-button context-bar__info"
            aria-label={detailsTitle}
            aria-haspopup="dialog"
            onClick={() => setOpen(true)}
          >
            <span aria-hidden="true">ⓘ</span>
          </button>
        )}
      </div>

      {hasDetails && (
        <Overlay open={open} onClose={() => setOpen(false)} label={detailsTitle} className="context-sheet">
          <div className="sheet__head">
            <div>
              <p className="sheet__eyebrow">Context</p>
              <h2 className="sheet__title">{title}</h2>
            </div>
            <button className="overlay__close" type="button" onClick={() => setOpen(false)} aria-label="닫기">
              <span aria-hidden="true">×</span>
            </button>
          </div>
          <div className="sheet__body">{details}</div>
        </Overlay>
      )}
    </div>
  );
}

/** Definition rows used inside the Context Details sheet. */
export function ContextDetails({
  items,
  children,
}: {
  items: Array<{ key: string; value: ReactNode; note?: string }>;
  children?: ReactNode;
}) {
  return (
    <>
      <dl className="kv kv--1">
        {items.map((item) => (
          <div className="kv__row" key={item.key}>
            <dt>{item.key}</dt>
            <dd>
              <span className="kv__value">{item.value}</span>
              {item.note && <span className="kv__note">{item.note}</span>}
            </dd>
          </div>
        ))}
      </dl>
      {children}
    </>
  );
}
