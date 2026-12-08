/**
 * Display helpers. Nothing here may turn "not measured" into a number —
 * `null` stays visible as N/A / Pending (BENCH-03).
 */

export const NOT_MEASURED = 'N/A';
export const PENDING = 'Pending';

export function formatMeasurement(value: number | null | undefined, digits?: number): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) return NOT_MEASURED;
  if (typeof digits === 'number') return value.toFixed(digits);
  return Number.isInteger(value) ? String(value) : String(Number(value.toFixed(2)));
}

export function formatCount(value: number | null | undefined, unit?: string): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) return NOT_MEASURED;
  return unit ? `${value} ${unit}` : String(value);
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return NOT_MEASURED;
  return iso.slice(0, 10);
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return NOT_MEASURED;
  return iso.replace('T', ' ').replace('Z', ' UTC');
}

/** `pure-llm` → `Pure LLM` only when the dataset has no label. */
export function humanizeId(id: string): string {
  return id
    .split('-')
    .map((part) => (part.length <= 3 ? part.toUpperCase() : part.charAt(0).toUpperCase() + part.slice(1)))
    .join(' ');
}

export type StatusTone = 'neutral' | 'accent' | 'ok' | 'warn' | 'danger';

export function benchmarkStatusTone(status: string): StatusTone {
  switch (status) {
    case 'complete':
      return 'ok';
    case 'partial':
      return 'warn';
    case 'error':
      return 'danger';
    default:
      return 'neutral';
  }
}

export function labelStatus(status: string): string {
  switch (status) {
    case 'pending':
      return 'Pending';
    case 'partial':
      return 'Partial';
    case 'complete':
      return 'Complete';
    case 'error':
      return 'Data error';
    case 'active':
      return 'Active';
    case 'planned':
      return 'Not started';
    case 'paused':
      return 'Paused';
    case 'completed':
      return 'Completed';
    case 'verified':
      return 'Verified';
    case 'failed':
      return 'Failed';
    case 'not-verified':
      return 'Not verified';
    case 'running':
      return 'Running';
    case 'aborted':
      return 'Aborted';
    /* More than one published track with different benchmark states (status bar). */
    case 'mixed':
      return 'Mixed';
    case 'in-progress':
      return 'In progress';
    case 'not-started':
      return 'Not started';
    default:
      return status;
  }
}
