import { useEffect, useRef, type RefObject } from 'react';

/**
 * Keyboard contract shared by every overlay (drawer, sheet, modal):
 * focus moves into the panel when it opens, Tab cycles inside it, Escape
 * closes it, and focus returns to the control that opened it (QA-19).
 *
 * `open` may stay true while another overlay takes over; `enabled` lets the
 * caller keep the trap off in that case.
 */
export function useDialogFocus(
  open: boolean,
  panelRef: RefObject<HTMLElement | null>,
  onClose: () => void,
) {
  const openerRef = useRef<HTMLElement | null>(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;

  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const panel = panelRef.current;

    const focusable = () =>
      [
        ...(panel?.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]):not([tabindex="-1"]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])',
        ) ?? []),
      ];

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.stopPropagation();
        closeRef.current();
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

    document.addEventListener('keydown', onKeyDown);
    const initial = panel?.querySelector<HTMLElement>('[data-autofocus]') ?? focusable()[0];
    /* One frame after the overlay becomes visible: focusing a still-hidden node
       is a silent no-op, which would leave focus on the opener. */
    /* The panel is still `visibility: hidden` for the first frame of its open
       transition, and focus() on such a node is a silent no-op. */
    let timer = 0;
    const frame = window.requestAnimationFrame(() => {
      timer = window.setTimeout(() => initial?.focus(), 120);
    });

    return () => {
      window.cancelAnimationFrame(frame);
      window.clearTimeout(timer);
      document.removeEventListener('keydown', onKeyDown);
      openerRef.current?.focus?.();
      openerRef.current = null;
    };
  }, [open, panelRef]);
}
