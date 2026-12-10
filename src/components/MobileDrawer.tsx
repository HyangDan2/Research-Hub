import { useRef } from 'react';
import { createPortal } from 'react-dom';
import { NavLink } from 'react-router-dom';
import { GITHUB_URL, HQ_URL, NAV_ITEMS } from '../app/navigation';
import { useWorkspaceSubNavItems } from '../app/workspaceNav';
import { useDialogFocus } from '../lib/useDialog';
import { BrandMarkSmall } from './BrandLockup';
import { ThemeSlideToggle } from './ThemeSlideToggle';

/**
 * Global navigation drawer (WO-RH-HF02 WP-01).
 *
 * Below 1180px the header tabs would need a second row, so every global tab and
 * the current workspace's sub navigation move into this one drawer, opened by
 * the single hamburger. Choosing anything closes it (QA-19 keyboard contract
 * preserved: focus enters, Tab stays inside, Escape closes).
 *
 * The drawer is a portal onto <body>, never a child of the header: the header
 * carries `backdrop-filter`, which makes it the containing block for fixed
 * descendants and caps their paint inside its own stacking context. Rendered
 * there, this `position: fixed` drawer was clipped to the 63px header row and
 * painted below the share button and the Info sheet — the drawer behind the UI.
 */
export function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const panelRef = useRef<HTMLDivElement>(null);
  const { items: subItems, title: subTitle } = useWorkspaceSubNavItems();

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
          <p className="drawer__group-title">Workspaces</p>
          <nav className="drawer-nav" id="mobile-menu-nav" aria-label="Research Hub workspaces" data-nav-group="global">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.id}
                to={item.path}
                onClick={onClose}
                className={({ isActive }) => `drawer-item${isActive ? ' is-current' : ''}`}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          {subItems.length > 0 && (
            <section className="drawer__sub" aria-label={subTitle ? `${subTitle} 하위 메뉴` : '현재 Workspace 메뉴'} data-nav-group="workspace">
              <p className="drawer__group-title">{subTitle || '현재 Workspace'}</p>
              <nav className="drawer-nav drawer-nav--sub">
                {subItems.map((item) =>
                  item.to && !item.onSelect ? (
                    <NavLink
                      key={item.id}
                      to={item.to}
                      onClick={onClose}
                      className={`drawer-item drawer-item--sub${item.active ? ' is-current' : ''}`}
                    >
                      {item.label}
                    </NavLink>
                  ) : (
                    <button
                      key={item.id}
                      type="button"
                      className={`drawer-item drawer-item--sub${item.active ? ' is-current' : ''}`}
                      disabled={item.disabled}
                      onClick={() => {
                        item.onSelect?.();
                        onClose();
                      }}
                    >
                      {item.label}
                    </button>
                  ),
                )}
              </nav>
            </section>
          )}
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
