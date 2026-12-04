import { useEffect, useRef } from 'react';
import { GITHUB_URL, HQ_URL } from '../app/navigation';
import { BrandMarkSmall } from './BrandLockup';
import { NavTabs } from './NavTabs';

/**
 * Mobile menu drawer. Opens focus on the first workspace link, traps Tab inside
 * the panel, closes on Escape and hands focus back to the header menu button
 * (QA-19).
 */
export function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const panelRef = useRef<HTMLDivElement>(null);
  const openerRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;

    const focusable = () =>
      [...(panelRef.current?.querySelectorAll<HTMLElement>('a[href], button:not([tabindex="-1"])') ?? [])];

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
    const firstItem = panelRef.current?.querySelector<HTMLElement>('.drawer-item');
    firstItem?.focus();

    return () => {
      document.removeEventListener('keydown', onKey);
      openerRef.current?.focus();
      openerRef.current = null;
    };
  }, [open, onClose]);

  return (
    <div className={`drawer ${open ? 'is-open' : ''}`} aria-hidden={open ? undefined : 'true'}>
      <button className="drawer__backdrop" type="button" tabIndex={-1} aria-label="메뉴 닫기" onClick={onClose} />
      <div className="drawer__panel" id="mobile-menu" ref={panelRef} role="dialog" aria-modal="true" aria-label="Research Hub 메뉴">
        <div className="drawer__head">
          <span className="drawer__brand">
            <BrandMarkSmall />
            <strong>Research Hub</strong>
          </span>
          <button className="drawer__close" type="button" onClick={onClose} aria-label="메뉴 닫기">
            <span aria-hidden="true">×</span>
          </button>
        </div>
        <NavTabs variant="drawer" />
        <div className="drawer__foot">
          <a href={HQ_URL} target="_blank" rel="noreferrer noopener">
            HD2Lab HQ ↗
          </a>
          <a href={GITHUB_URL} target="_blank" rel="noreferrer noopener">
            GitHub ↗
          </a>
        </div>
      </div>
    </div>
  );
}
