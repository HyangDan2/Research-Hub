/**
 * Latest-first ordering (WO-RH-HF02 WP-04).
 *
 * Collections sort by `updatedAt` descending; equal timestamps keep a stable
 * order by unique id. A missing date is not guessed: it sorts last and is
 * labelled `Unknown` in the UI. Fixed-order lists (roadmap stages, evaluation
 * axes, document TOC) never go through this module.
 */

/** ISO 8601 date or date-time → epoch ms; anything else → null. */
export function toTimestamp(value: string | null | undefined): number | null {
  if (!value) return null;
  const text = value.trim();
  if (!/^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:?\d{2})?)?$/.test(text)) {
    return null;
  }
  const normalized = text.includes('T') || text.includes(' ') ? text.replace(' ', 'T') : `${text}T00:00:00Z`;
  const parsed = Date.parse(normalized);
  return Number.isNaN(parsed) ? null : parsed;
}

export function compareLatestFirst(
  left: { updatedAt?: string | null; id: string },
  right: { updatedAt?: string | null; id: string },
): number {
  const leftAt = toTimestamp(left.updatedAt);
  const rightAt = toTimestamp(right.updatedAt);
  if (leftAt !== null && rightAt !== null && leftAt !== rightAt) return rightAt - leftAt;
  if (leftAt !== null && rightAt === null) return -1;
  if (leftAt === null && rightAt !== null) return 1;
  return left.id.localeCompare(right.id);
}

/** Sorts a copy; the caller's array (often dataset state) is never mutated. */
export function sortLatestFirst<T>(
  items: readonly T[],
  getUpdatedAt: (item: T) => string | null | undefined,
  getId: (item: T) => string,
): T[] {
  return items
    .map((item) => ({ item, updatedAt: getUpdatedAt(item), id: getId(item) }))
    .sort((left, right) => compareLatestFirst(left, right))
    .map((entry) => entry.item);
}

/** `2026-12-09` / `2026-12-09 08:23` / `Unknown` — never the current clock. */
export function updatedLabel(value: string | null | undefined, withTime = false): string {
  const timestamp = toTimestamp(value);
  if (timestamp === null) return 'Unknown';
  const iso = new Date(timestamp).toISOString();
  return withTime ? `${iso.slice(0, 10)} ${iso.slice(11, 16)} UTC` : iso.slice(0, 10);
}
