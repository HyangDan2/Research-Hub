import { useRef } from 'react';
import { createPortal } from 'react-dom';
import { NavLink } from 'react-router-dom';
import { GITHUB_URL, HQ_URL, NAV_ITEMS } from '../app/navigation';
import { useDialogFocus } from '../lib/useDialog';
import { BrandMarkSmall } from './BrandLockup';
import { ThemeSlideToggle } from './ThemeSlideToggle';

/**
 * Global navigation drawer below 1180px. It is a portal onto <body> so the
 * header's backdrop-filter never clips its fixed position.
 */
export function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const panelRef = useRef<HTMLDivElement>(null);
  useDialogFocus(open, panelRef, onClose);

  const drawer = (
    <div className={`drawer ${open ? 'is-open' : ''}`} data-drawer="nav" aria-hidden={open ? undefined : 'true'}>
      <button className="drawer__backdrop" type="button" tabIndex={-1} aria-label="메뉴 닫기" onClick={onClose} />
      <div className="drawer__panel" id="mobile-menu" ref={panelRef} role="dialog" aria-modal="true" aria-label="Research Hub 메뉴">
        <div className="drawer__head">
          <span className="drawer__brand">
            <BrandMarkSmall />
            <strong>Research Hub</strong>
          </span>
          <button className="drawer__close" type="button" onClick={onClose} aria-label="메뉴 닫기" data-autofocus>
            <span aria-hidden="true">×</span>
          </button>
        </div>

        <div className="drawer__scroll">
          <p className="drawer__group-title">Views</p>
          <nav className="drawer-nav" id="mobile-menu-nav" aria-label="Research Hub 보기">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.id}
                to={item.path}
                end={item.path === '/'}
                onClick={onClose}
                className={({ isActive }) => `drawer-item${isActive ? ' is-current' : ''}`}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="drawer__foot">
          <ThemeSlideToggle className="drawer__theme" />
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

  return createPortal(drawer, document.body);
}
