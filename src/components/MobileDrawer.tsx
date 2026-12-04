import { useEffect, useRef } from 'react';
import { GITHUB_URL, HQ_URL } from '../app/navigation';
import { BrandMarkSmall } from './BrandLockup';
import { NavTabs } from './NavTabs';

export function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    const focusable = panelRef.current?.querySelector<HTMLElement>('a, button');
    focusable?.focus();
    return () => document.removeEventListener('keydown', onKey);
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
