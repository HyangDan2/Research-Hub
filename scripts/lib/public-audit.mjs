/**
 * Public artifact audit (WO-RESEARCH-HUB-R100 §8 / QA-20).
 *
 * Everything GitHub Pages serves is public. This scanner walks the shipped
 * surface — `dist/` after a production build, or `public/` when the build has
 * not run yet — plus the components that end up in the bundle, and reports any
 * string that would leak a credential, a private URL, an internal address or a
 * local path.
 *
 * Shared by `scripts/audit-public.mjs`, the browser QA runner and
 * `tests/public-audit.test.ts`, so CI, the release report and the unit tests
 * all assert the same rule set.
 */
import { readdir, readFile, stat } from 'node:fs/promises';
import path from 'node:path';

const TEXT_EXTENSIONS = new Set([
  '.html',
  '.js',
  '.mjs',
  '.cjs',
  '.ts',
  '.tsx',
  '.css',
  '.json',
  '.md',
  '.txt',
  '.svg',
  '.xml',
  '.map',
  '.csv',
  '.yml',
  '.yaml',
]);

const SKIP_DIRECTORIES = new Set(['node_modules', '.git', 'dist', 'coverage']);

/**
 * Each rule is either a regular expression or a function over a line.
 * `allow` lists literal substrings that make a match legitimate (documented in
 * `docs/QA_REPORT.md`); nothing here suppresses a whole file silently.
 */
export const RULES = [
  {
    id: 'github-token',
    label: 'GitHub token',
    pattern: /\b(?:gh[pousr]_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{20,})\b/,
  },
  {
    id: 'openai-style-key',
    label: 'API key (sk-/AIza/AKIA/xox)',
    pattern: /\b(?:sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|AKIA[0-9A-Z]{16}|xox[abp]-[A-Za-z0-9-]{10,})\b/,
  },
  {
    id: 'jwt',
    label: 'JSON Web Token',
    pattern: /\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}\b/,
  },
  {
    id: 'bearer',
    label: 'Authorization bearer value',
    pattern: /Authorization\s*[:=]\s*['"]?Bearer\s+[A-Za-z0-9._-]{12,}/i,
  },
  {
    id: 'credential-assignment',
    label: 'Credential assignment',
    pattern: /(?:api[_-]?key|apikey|secret|password|passwd|client[_-]?secret)\s*[:=]\s*['"][^'"\s]{8,}['"]/i,
    // Design-token CSS (--password-…) and aria/attribute names are not credentials.
    allow: ['--', 'aria-', 'data-'],
  },
  {
    id: 'local-path',
    label: 'Local filesystem path',
    pattern: /(?:\/Users\/[A-Za-z0-9._-]+|\/home\/[A-Za-z0-9._-]+|\/workspace\/|\/private\/var\/|[A-Za-z]:\\\\Users\\\\[A-Za-z0-9._-]+)/,
  },
  {
    id: 'loopback',
    label: 'Loopback / dev host',
    pattern: /\b(?:127\.0\.0\.1|0\.0\.0\.0|localhost):\d{2,5}\b/,
    // The QA harness documents its own preview server; shipped code must not.
    allow: ['scripts/', 'tests/', 'docs/'],
  },
  {
    id: 'private-network',
    label: 'Private network address',
    pattern: /\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b/,
  },
  {
    id: 'private-host',
    label: 'Private or internal host',
    pattern: /https?:\/\/(?:[a-z0-9-]+\.)*(?:duckdns\.org|lgdisplay(?:\.com)?|internal|corp|intranet)\b|\b[a-z0-9-]+\.(?:duckdns\.org|lgdisplay\.com)\b/i,
  },
  {
    id: 'absolute-file-url',
    label: 'file:// URL',
    pattern: /file:\/\/[^\s'"<>]+/,
  },
];

/** External CDN / remote script hosts — the bundle must be self-contained (ARCH-01). */
export const EXTERNAL_HOST_RULE = /(?:src|href)\s*=\s*["']https?:\/\/(?!hyangdan2\.github\.io)[a-z0-9.-]+/i;

async function walk(root, { skipExtensions = [] } = {}) {
  /** @type {string[]} */
  const files = [];
  async function visit(directory) {
    let entries;
    try {
      entries = await readdir(directory, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      const full = path.join(directory, entry.name);
      if (entry.isDirectory()) {
        if (SKIP_DIRECTORIES.has(entry.name)) continue;
        await visit(full);
        continue;
      }
      if (!entry.isFile()) continue;
      const extension = path.extname(entry.name).toLowerCase();
      if (!TEXT_EXTENSIONS.has(extension)) continue;
      if (skipExtensions.includes(extension)) continue;
      const stats = await stat(full);
      if (stats.size > 6 * 1024 * 1024) continue; // minified bundles are large but still scanned
      files.push(full);
    }
  }
  await visit(root);
  return files;
}

/**
 * @param {{ roots: string[], baseDir?: string, maxFindings?: number }} options
 * @returns {Promise<{ ok: boolean, scanned: number, roots: string[], findings: Array<{rule: string, file: string, line: number, excerpt: string}> }>}
 */
export async function auditPublicArtifacts({ roots, baseDir = process.cwd(), maxFindings = 50 } = {}) {
  if (!roots || roots.length === 0) throw new Error('auditPublicArtifacts needs at least one root');
  const findings = [];
  let scanned = 0;

  for (const root of roots) {
    const absoluteRoot = path.resolve(baseDir, root);
    const files = await walk(absoluteRoot);
    for (const file of files) {
      const relative = path.relative(baseDir, file);
      const text = await readFile(file, 'utf8');
      scanned += 1;
      const lines = text.split('\n');
      for (const [index, line] of lines.entries()) {
        for (const rule of RULES) {
          if (!rule.pattern.test(line)) continue;
          if (rule.allow && rule.allow.some((token) => relative.includes(token))) continue;
          findings.push({
            rule: rule.id,
            file: relative,
            line: index + 1,
            excerpt: line.trim().slice(0, 160),
          });
          if (findings.length >= maxFindings) break;
        }
        if (findings.length >= maxFindings) break;
      }
      if (findings.length >= maxFindings) break;
    }
    if (findings.length >= maxFindings) break;
  }

  return { ok: findings.length === 0, scanned, roots, findings };
}

/** Reports remote <script>/<link> hosts that would break the zero-CDN rule. */
export async function auditExternalHosts({ roots, baseDir = process.cwd() } = {}) {
  const findings = [];
  for (const root of roots) {
    const files = await walk(path.resolve(baseDir, root), { skipExtensions: ['.md', '.json'] });
    for (const file of files) {
      if (!['.html', '.css'].includes(path.extname(file).toLowerCase())) continue;
      const text = await readFile(file, 'utf8');
      const lines = text.split('\n');
      for (const [index, line] of lines.entries()) {
        if (EXTERNAL_HOST_RULE.test(line)) {
          findings.push({
            rule: 'external-host',
            file: path.relative(baseDir, file),
            line: index + 1,
            excerpt: line.trim().slice(0, 160),
          });
        }
      }
    }
  }
  return { ok: findings.length === 0, findings };
}
