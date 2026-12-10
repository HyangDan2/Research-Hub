import type { PageInfo } from '../lib/pagination';

/**
 * `1–10 of 37   ‹ 1 / 4 ›` (WO-RH-HF02 WP-05).
 * The data attributes are the machine-readable half of the same contract.
 */
export function Pagination({
  info,
  onPage,
  label = '목록 페이지',
  className = '',
}: {
  info: PageInfo;
  onPage: (page: number) => void;
  label?: string;
  className?: string;
}) {
  return (
    <nav
      className={`pagination ${className}`}
      aria-label={label}
      data-hf02-pagination
      data-page={info.page}
      data-pages={info.pages}
      data-total={info.total}
      data-page-size={info.size}
    >
      <span className="pagination__range">{info.label}</span>
      <span className="pagination__controls">
        <button
          type="button"
          className="pagination__step"
          onClick={() => onPage(info.page - 1)}
          disabled={info.page <= 0}
          aria-label="이전 페이지"
        >
          ‹
        </button>
        <span className="pagination__page" aria-current="page">
          {info.page + 1} / {info.pages}
        </span>
        <button
          type="button"
          className="pagination__step"
          onClick={() => onPage(info.page + 1)}
          disabled={info.page >= info.pages - 1}
          aria-label="다음 페이지"
        >
          ›
        </button>
      </span>
    </nav>
  );
}
