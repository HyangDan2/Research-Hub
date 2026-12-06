import { useCallback, useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { GITHUB_URL, HQ_URL } from '../app/navigation';
import { BrandLockup } from './BrandLockup';
import { NavDrawer } from './NavDrawer';
import { NavTabs } from './NavTabs';

/**
 * Brand header. One row: lockup, primary workspace navigation, utilities.
 * The workspace menu exists exactly once per breakpoint (tabs on wide screens,
 * the `☰` overflow drawer below 1024px) — never both at the same time.
 */
export function AppHeader() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const closeMenu = useCallback(() => setMenuOpen(false), []);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  return (
    <header className="app-header" data-region="brand-header">
      <div className="app-header__brand">
        <BrandLockup />
      </div>

      <NavTabs />

      <div className="header-actions">
        <div className="theme-slot" data-hd2-theme-slot />
        <div className="share-slot" data-share-slot />
        <a className="header-link" href={HQ_URL} target="_blank" rel="noreferrer noopener">
          HQ<span className="header-link__arrow" aria-hidden="true">↗</span>
        </a>
        <a className="header-link" href={GITHUB_URL} target="_blank" rel="noreferrer noopener">
          GitHub<span className="header-link__arrow" aria-hidden="true">↗</span>
        </a>
        <button
          className="menu-button"
          type="button"
          data-nav-toggle
          aria-expanded={menuOpen}
          aria-controls="app-menu"
          aria-label={menuOpen ? '메뉴 닫기' : '메뉴 열기'}
          onClick={() => setMenuOpen((value) => !value)}
        >
          <span className="menu-icon" aria-hidden="true" />
        </button>
      </div>

      <NavDrawer open={menuOpen} onClose={closeMenu} />
    </header>
  );
}
