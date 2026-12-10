/**
 * HD2Markdown Viewer export-bundle adapter (WO-RH-HF02 WP-07).
 *
 * The viewer names an exported document `posts/{slug}-{hash8}.md` and its images
 * `assets/{hash12}.{ext}`. This hub keeps its files where they are — the paths
 * come from `publications.json` and `evidence/evidence.json` — so the adapter
 * only has to recognise a bundle path and point back at the file that already
 * exists. Nothing is moved, renamed or duplicated.
 */

export type BundlePath =
  | { kind: 'post'; name: string; slug: string; hash8: string }
  | { kind: 'asset'; name: string; hash12: string; ext: string }
  | { kind: 'other'; name: string };

export function parseBundlePath(value: string): BundlePath {
  const path = String(value ?? '').replace(/\\/g, '/').replace(/^\.\//, '');
  const name = path.split('/').pop() ?? path;

  const post = /(?:^|\/)posts\/(.+)-([0-9a-f]{8})\.(?:md|markdown)$/i.exec(path);
  if (post) return { kind: 'post', name, slug: post[1], hash8: post[2].toLowerCase() };

  const asset = /(?:^|\/)assets\/([0-9a-f]{12})\.([a-z0-9]+)$/i.exec(path);
  if (asset) return { kind: 'asset', name, hash12: asset[1].toLowerCase(), ext: asset[2].toLowerCase() };

  return { kind: 'other', name };
}

/** Filesystem-safe slug the viewer would give a document title/id. */
export function bundleSlug(text: string): string {
  return (
    String(text ?? '')
      .toLowerCase()
      .trim()
      .replace(/[^\w가-힣\s-]/g, '')
      .replace(/\s+/g, '-')
      .replace(/-{2,}/g, '-')
      .slice(0, 60) || 'document'
  );
}

/** First 8 hex characters of a SHA-256 digest, the viewer's `{hash8}`. */
export function shortHash(hash: string, length: number): string {
  return String(hash ?? '').toLowerCase().replace(/[^0-9a-f]/g, '').slice(0, length);
}

export interface BundleDocumentRef {
  id: string;
  file: string;
  title?: string;
}

/**
 * Finds the publication a bundle path refers to. The slug is matched against
 * the document id, its file base name and its title; when the caller knows the
 * file digest the `{hash8}` is checked too, so a stale bundle cannot open the
 * wrong document.
 */
export function matchBundleDocument<T extends BundleDocumentRef>(
  documents: T[],
  path: string,
  digest?: string,
): T | undefined {
  const parsed = parseBundlePath(path);
  if (parsed.kind !== 'post') return undefined;
  const base = parsed.slug.toLowerCase();
  const candidate = documents.find((document) => {
    const fileBase = document.file.replace(/\.[^.]+$/, '').toLowerCase();
    const idSlug = bundleSlug(document.id);
    const titleSlug = document.title ? bundleSlug(document.title) : '';
    return fileBase === base || idSlug === base || titleSlug === base;
  });
  if (!candidate) return undefined;
  if (digest && shortHash(digest, 8) !== parsed.hash8) return undefined;
  return candidate;
}

export interface BundleAssetRef {
  id: string;
  sha256: string;
  path: string;
}

/** `[hash12][ext]?` → the artifact whose sha256 starts with that hash. */
export function matchBundleAsset<T extends BundleAssetRef>(assets: T[], path: string): T | undefined {
  const parsed = parseBundlePath(path);
  if (parsed.kind !== 'asset') return undefined;
  return assets.find(
    (asset) =>
      shortHash(asset.sha256, 12) === parsed.hash12 &&
      asset.path.toLowerCase().endsWith(`.${parsed.ext}`),
  );
}

/** Absolute URL the viewer fetches for `?url=`. */
export function viewerSourceUrl(origin: string, baseUrl: string, dataPath: string): string {
  const base = `${origin}${baseUrl}`.replace(/\/?$/, '/');
  return `${base}data/${dataPath.replace(/^\/+/, '')}`;
}

export function viewerOpenUrl(origin: string, baseUrl: string, dataPath: string): string {
  return `https://hyangdan2.github.io/PKPilot0008/?url=${encodeURIComponent(viewerSourceUrl(origin, baseUrl, dataPath))}`;
}
