import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { useDrawers } from '../app/drawers';
import { GITHUB_URL, HQ_URL } from '../app/navigation';
import { BrandLockup } from './BrandLockup';
import { MobileDrawer } from './MobileDrawer';
import { NavTabs } from './NavTabs';

/**
 * One header row (WP-01): brand, the global tabs in the free space to its
 * right, then theme/link/menu actions. Below 1180px the tabs move into the
 * hamburger drawer instead of wrapping onto a second row, so the header never
 * grows and no separate Global Navigation row exists at any width.
 */
export function AppHeader() {
  const location = useLocation();
  const { active, open, close } = useDrawers();
  const navOpen = active === 'nav';

  useEffect(() => {
    close();
  }, [location.pathname, close]);

  return (
    <header className="app-header">
      <div className="app-header__brand">
        <BrandLockup />
      </div>

      <NavTabs />

      <div className="header-actions">
        {/* The shared runtime (`assets/hd2lab/hd2-theme.js`) docks its sun/moon
            switch into the first [data-hd2-theme-slot]. The slot is its own box
            immediately left of HQ, so the switch never trails the links: every
            hub keeps the theme switch on HQ's left. */}
        <span className="header-actions__theme" data-hd2-theme-slot />
        <a className="header-link" href={HQ_URL} target="_blank" rel="noreferrer noopener">
          HQ<span className="header-link__arrow" aria-hidden="true">↗</span>
        </a>
        <a className="header-link" href={GITHUB_URL} target="_blank" rel="noreferrer noopener">
          GitHub<span className="header-link__arrow" aria-hidden="true">↗</span>
        </a>
        <button
          className="menu-button"
          type="button"
          aria-expanded={navOpen}
          aria-controls="mobile-menu"
          aria-label={navOpen ? '메뉴 닫기' : '메뉴 열기'}
          onClick={() => (navOpen ? close() : open('nav'))}
        >
          <span className="menu-icon" aria-hidden="true" />
        </button>
      </div>

      <MobileDrawer open={navOpen} onClose={close} />
    </header>
  );
}
