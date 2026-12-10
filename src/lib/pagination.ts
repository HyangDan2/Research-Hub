/**
 * Pagination contract (WO-RH-HF02 WP-05).
 *
 * Every research collection list renders at most `PAGE_SIZE` items and shows
 * `1–10 of 37   ‹ 1 / 4 ›`. There is no infinite scroll and no "show all" —
 * the same rule applies to a list of two items and to a list of a hundred.
 */

export const PAGE_SIZE = 10;

export interface PageInfo {
  /** Zero-based, clamped to a valid page. */
  page: number;
  pages: number;
  total: number;
  size: number;
  /** One-based first and last row on this page; 0 when the list is empty. */
  start: number;
  end: number;
  /** `1–10 of 37`, or `0 of 0` for an empty list. */
  label: string;
}

export function pageInfo(total: number, page: number, size: number = PAGE_SIZE): PageInfo {
  const safeTotal = Math.max(0, Math.floor(total));
  const safeSize = Math.max(1, Math.floor(size));
  const pages = Math.max(1, Math.ceil(safeTotal / safeSize));
  const safePage = Math.min(Math.max(0, Math.floor(page)), pages - 1);
  const start = safeTotal === 0 ? 0 : safePage * safeSize + 1;
  const end = Math.min(safeTotal, (safePage + 1) * safeSize);
  return {
    page: safePage,
    pages,
    total: safeTotal,
    size: safeSize,
    start,
    end,
    label: safeTotal === 0 ? '0 of 0' : `${start}–${end} of ${safeTotal}`,
  };
}

export function pageSlice<T>(items: readonly T[], page: number, size: number = PAGE_SIZE): T[] {
  const info = pageInfo(items.length, page, size);
  return items.slice(info.page * info.size, info.page * info.size + info.size);
}

/** Never render more than the contract allows, whatever a caller passes. */
export function boundedPageSize(size: number | undefined, max: number = PAGE_SIZE): number {
  if (!size || !Number.isFinite(size)) return max;
  return Math.min(Math.max(1, Math.floor(size)), max);
}
