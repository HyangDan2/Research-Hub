import { NavLink } from 'react-router-dom';
import { NAV_ITEMS } from '../app/navigation';

export function NavTabs({ variant = 'header' }: { variant?: 'header' | 'drawer' }) {
  return (
    <nav className={variant === 'header' ? 'top-nav' : 'drawer-nav'} aria-label="Research Hub workspaces">
      {NAV_ITEMS.map((item) => (
        <NavLink
          key={item.id}
          to={item.path}
          className={({ isActive }) => `${variant === 'header' ? 'nav-tab' : 'drawer-item'}${isActive ? ' is-current' : ''}`}
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}
