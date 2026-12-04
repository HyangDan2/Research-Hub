import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { GITHUB_URL, HQ_URL } from '../app/navigation';
import { BrandLockup } from './BrandLockup';
import { MobileDrawer } from './MobileDrawer';
import { NavTabs } from './NavTabs';

export function AppHeader() {
  const [open, setOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  return (
    <header className="app-header">
      <div className="app-header__brand">
        <BrandLockup />
      </div>

      <NavTabs />

      <div className="header-actions" data-hd2-theme-slot>
        <a className="header-link" href={HQ_URL} target="_blank" rel="noreferrer noopener">
          HQ<span className="header-link__arrow" aria-hidden="true">↗</span>
        </a>
        <a className="header-link" href={GITHUB_URL} target="_blank" rel="noreferrer noopener">
          GitHub<span className="header-link__arrow" aria-hidden="true">↗</span>
        </a>
        <button
          className="menu-button"
          type="button"
          aria-expanded={open}
          aria-controls="mobile-menu"
          aria-label={open ? '메뉴 닫기' : '메뉴 열기'}
          onClick={() => setOpen((value) => !value)}
        >
          <span className="menu-icon" aria-hidden="true" />
        </button>
      </div>

      <MobileDrawer open={open} onClose={() => setOpen(false)} />
    </header>
  );
}
