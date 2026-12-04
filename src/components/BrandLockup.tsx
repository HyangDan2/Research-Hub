import { Link } from 'react-router-dom';

/** Official HD2Lab lockup: CSS Skew Mark + wordmark + suffix (BRAND-02, §4.2). */
export function BrandLockup({ to = '/overview' }: { to?: string }) {
  return (
    <Link className="brand" to={to} aria-label="HD2Lab Research Hub — Overview">
      <span className="mark" aria-hidden="true" />
      <span className="brand-name">HD2Lab</span>
      <em>Research Hub</em>
    </Link>
  );
}

export function BrandMarkSmall() {
  return <span className="mark mark-sm" aria-hidden="true" />;
}
