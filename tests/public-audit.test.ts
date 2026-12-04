import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
// Plain ESM helper shared with scripts/ (no bundled types).
import { auditPublicArtifacts } from '../scripts/lib/public-audit.mjs';

/**
 * QA-20: nothing that ships is allowed to carry a credential, a private URL, an
 * internal address or a local path. The scanner has its own negative control so
 * a passing run means the rule set was applied, not that it silently matched
 * nothing.
 */
describe('public artifact audit (QA-20)', () => {
  it('finds no sensitive string in the shipped surface', async () => {
    const result = await auditPublicArtifacts({ roots: ['public', 'src'] });
    expect(result.scanned).toBeGreaterThan(15);
    expect(result.findings).toEqual([]);
  });

  it('detects a planted token, a local path and an internal address', async () => {
    const dir = await mkdtemp(path.join(os.tmpdir(), 'rh-audit-'));
    try {
      await writeFile(
        path.join(dir, 'leak.json'),
        [
          JSON.stringify({ token: 'ghp_0123456789abcdefghijABCDEFGHIJ' }),
          'source: /Users/shim/private/data.json',
          'internal: http://192.168.0.12:8080/admin',
        ].join('\n'),
        'utf8'
      );
      const result = await auditPublicArtifacts({ roots: ['.'], baseDir: dir });
      const rules = result.findings.map((finding: { rule: string }) => finding.rule);
      expect(rules).toContain('github-token');
      expect(rules).toContain('local-path');
      expect(rules).toContain('private-network');
      expect(result.ok).toBe(false);
    } finally {
      await rm(dir, { recursive: true, force: true });
    }
  });

  it('does not flag ordinary design tokens or prose', async () => {
    const dir = await mkdtemp(path.join(os.tmpdir(), 'rh-audit-clean-'));
    try {
      await writeFile(
        path.join(dir, 'ok.css'),
        ':root { --token-gap: 8px; --password-field-width: 240px; }\n/* token budget and internal review are different words */',
        'utf8'
      );
      const result = await auditPublicArtifacts({ roots: ['.'], baseDir: dir });
      expect(result.findings).toEqual([]);
    } finally {
      await rm(dir, { recursive: true, force: true });
    }
  });
});
