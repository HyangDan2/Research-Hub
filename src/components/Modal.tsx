import { useEffect, useRef, type ReactNode } from 'react';

/**
 * Dialog with the keyboard contract QA-19 asks for: focus moves into the panel
 * when it opens, Tab cycles inside it, Escape closes it, and focus returns to
 * the control that opened it.
 */
export function Modal({
  open,
  title,
  onClose,
  children,
  footer,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
}) {
  const panelRef = useRef<HTMLDivElement>(null);
  const openerRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;

    const focusable = () =>
      [...(panelRef.current?.querySelectorAll<HTMLElement>('a[href], button:not([tabindex="-1"]), input, select, textarea, [tabindex]:not([tabindex="-1"])') ?? [])];

    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.stopPropagation();
        onClose();
        return;
      }
      if (event.key !== 'Tab') return;
      const items = focusable();
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener('keydown', onKey);
    focusable()[0]?.focus();

    return () => {
      document.removeEventListener('keydown', onKey);
      openerRef.current?.focus();
      openerRef.current = null;
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="modal" role="presentation">
      <button className="modal__backdrop" type="button" aria-label="닫기" tabIndex={-1} onClick={onClose} />
      <div className="modal__panel" role="dialog" aria-modal="true" aria-label={title} ref={panelRef}>
        <header className="modal__head">
          <h2>{title}</h2>
          <button className="modal__close" type="button" onClick={onClose} aria-label="닫기">
            <span aria-hidden="true">×</span>
          </button>
        </header>
        <div className="modal__body">{children}</div>
        {footer && <footer className="modal__foot">{footer}</footer>}
      </div>
    </div>
  );
}
