/** Display formatting helpers — pure, so the unit tests can pin them. */

/** `2026-12-23T10:44:00+09:00` → `2026-12-23 10:44 KST`. */
export function formatKst(iso: string): string {
  const match = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})/.exec(iso);
  if (match) return `${match[1]} ${match[2]} KST`;
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  const parts = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Asia/Seoul',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date);
  return `${parts.replace(',', '')} KST`;
}

/** `2026-12-23` → `2026.12.23`. */
export function formatDay(date: string): string {
  return date.includes('-') ? date.replaceAll('-', '.') : date;
}

/** `2026-12-23` → `12.23` (for the compact milestone rail). */
export function formatMonthDay(date: string): string {
  const parts = date.split('-');
  return parts.length === 3 ? `${parts[1]}.${parts[2]}` : date;
}
