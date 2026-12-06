import { GITHUB_URL, HQ_URL } from '../app/navigation';
import { BrandMarkSmall } from './BrandLockup';
import { NavTabs } from './NavTabs';
import { Overlay } from './Overlay';

/**
 * The single navigation menu (below 1024px). It is the only hamburger in the
 * application: workspace switching, the two external links and the build line
 * live here, so no second menu of the same purpose exists anywhere.
 */
export function NavDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <Overlay open={open} onClose={onClose} label="Research Hub 메뉴" className="nav-drawer" variant="right">
      <div className="nav-drawer__head">
        <span className="nav-drawer__brand">
          <BrandMarkSmall />
          <strong>Research Hub</strong>
        </span>
        <button className="overlay__close" type="button" onClick={onClose} aria-label="메뉴 닫기">
          <span aria-hidden="true">×</span>
        </button>
      </div>

      <p className="nav-drawer__label">Workspaces</p>
      <NavTabs variant="drawer" onNavigate={onClose} />

      <p className="nav-drawer__label">Links</p>
      <div className="nav-drawer__links">
        <a href={HQ_URL} target="_blank" rel="noreferrer noopener">
          HD2Lab HQ <span aria-hidden="true">↗</span>
        </a>
        <a href={GITHUB_URL} target="_blank" rel="noreferrer noopener">
          GitHub <span aria-hidden="true">↗</span>
        </a>
      </div>

      <p className="nav-drawer__note">Beyond Dimensions.</p>
    </Overlay>
  );
}
