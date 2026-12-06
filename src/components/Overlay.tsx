import { useEffect, useRef, type ReactNode } from 'react';
import { createPortal } from 'react-dom';

/**
 * One overlay primitive for every layer of the app (navigation menu, context
 * details, table of contents, stage details).
 *
 * Portalled to `document.body` on purpose: a fixed-position panel rendered
 * inside `.app-header` inherits the header's containing block (created by its
 * `backdrop-filter`), which used to squeeze the menu into the 68px header box
 * and let the page body show through it. Rendering at body level makes the
 * viewport the containing block again, so the layer is independent of whatever
 * chrome happens to be its opener — no z-index escalation involved.
 *
 * Contract: Escape and the backdrop close it, Tab stays inside, focus moves to
 * the first control on open and returns to the opener on close, and the rest of
 * the application is `inert` while it is open.
 */
export function Overlay({
  open,
  onClose,
  label,
  variant = 'right',
  className = '',
  children,
}: {
  open: boolean;
  onClose: () => void;
  label: string;
  variant?: 'right' | 'center';
  className?: string;
  children: ReactNode;
}) {
  const panelRef = useRef<HTMLDivElement>(null);
  const restoreRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const panel = panelRef.current;
    restoreRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;

    const focusables = () =>
      [
        ...(panel?.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]):not([tabindex="-1"]), input, select, textarea, [tabindex]:not([tabindex="-1"])',
        ) ?? []),
      ].filter((element) => element.getClientRects().length > 0);

    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        event.stopPropagation();
        onClose();
        return;
      }
      if (event.key !== 'Tab') return;
      const items = focusables();
      if (items.length === 0) {
        event.preventDefault();
        panel?.focus();
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === panel)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener('keydown', onKey, true);
    const shell = document.getElementById('root');
    shell?.setAttribute('inert', '');
    const frame = requestAnimationFrame(() => {
      (focusables()[0] ?? panel)?.focus();
    });

    return () => {
      cancelAnimationFrame(frame);
      document.removeEventListener('keydown', onKey, true);
      shell?.removeAttribute('inert');
      restoreRef.current?.focus();
      restoreRef.current = null;
    };
  }, [open, onClose]);

  if (!open) return null;

  return createPortal(
    <div className={`overlay overlay--${variant} ${className}`}>
      <button className="overlay__backdrop" type="button" tabIndex={-1} aria-label="닫기" onClick={onClose} />
      <div className="overlay__panel" role="dialog" aria-modal="true" aria-label={label} ref={panelRef} tabIndex={-1}>
        {children}
      </div>
    </div>,
    document.body,
  );
}
