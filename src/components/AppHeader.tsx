import { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { GITHUB_URL, HQ_URL, NAV_ITEMS } from '../app/navigation';
import { BrandLockup } from './BrandLockup';
import { MobileDrawer } from './MobileDrawer';

/**
 * One header row: brand, the two global tabs, then the theme switch / HQ / GitHub
 * links and the hamburger below 1180px. The theme switch docks into
 * [data-hd2-theme-slot], immediately left of HQ (shared hd2-theme.js).
 */
export function AppHeader() {
  const location = useLocation();
  const [navOpen, setNavOpen] = useState(false);

  useEffect(() => {
    setNavOpen(false);
  }, [location.pathname]);

  return (
    <header className="app-header">
      <div className="app-header__brand">
        <BrandLockup />
      </div>

      <nav className="top-nav" aria-label="Research Hub 보기">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.id}
            to={item.path}
            end={item.path === '/'}
            className={({ isActive }) => `nav-tab${isActive ? ' is-current' : ''}`}
          >
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="header-actions">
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
          onClick={() => setNavOpen((open) => !open)}
        >
          <span className="menu-icon" aria-hidden="true" />
        </button>
      </div>

      <MobileDrawer open={navOpen} onClose={() => setNavOpen(false)} />
    </header>
  );
}
