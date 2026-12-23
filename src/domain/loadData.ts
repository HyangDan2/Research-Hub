import type { DocsCatalog, ProgressBoard } from './schema';

function dataUrl(baseUrl: string, relativePath: string): string {
  const base = baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`;
  return `${base}data/${relativePath.replace(/^\/+/, '')}`;
}

async function fetchJson<T>(url: string): Promise<T> {
  const response = await fetch(url, { cache: 'no-cache' });
  if (!response.ok) throw new Error(`${response.status} ${response.statusText} — ${url}`);
  return (await response.json()) as T;
}

export function loadBoard(baseUrl: string): Promise<ProgressBoard> {
  return fetchJson<ProgressBoard>(dataUrl(baseUrl, 'progress-board.json'));
}

export function loadCatalog(baseUrl: string): Promise<DocsCatalog> {
  return fetchJson<DocsCatalog>(dataUrl(baseUrl, 'docs/catalog.json'));
}

export async function loadDocText(baseUrl: string, file: string): Promise<string> {
  const response = await fetch(dataUrl(baseUrl, `docs/${file}`), { cache: 'no-cache' });
  if (!response.ok) throw new Error(`${response.status} ${response.statusText} — ${file}`);
  return response.text();
}
