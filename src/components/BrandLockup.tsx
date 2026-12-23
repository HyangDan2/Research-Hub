import { Link } from 'react-router-dom';

/** Official HD2Lab lockup: CSS Skew Mark + wordmark + suffix (unchanged geometry). */
export function BrandLockup({ to = '/' }: { to?: string }) {
  return (
    <Link className="brand" to={to} aria-label="HD2Lab Research Hub — 진행현황판">
      <span className="mark" aria-hidden="true" />
      <span className="brand-name">HD2Lab</span>
      <em>Research Hub</em>
    </Link>
  );
}

export function BrandMarkSmall() {
  return <span className="mark mark-sm" aria-hidden="true" />;
}
