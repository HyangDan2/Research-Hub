#!/usr/bin/env node
/**
 * Public artifact audit CLI (§8 / QA-20).
 *
 *   node scripts/audit-public.mjs            # dist/ when built, plus public/ and src/
 *   node scripts/audit-public.mjs --strict   # also fail on remote script/link hosts
 *
 * Exits non-zero on any finding so the Pages workflow stops before publishing.
 */
import { existsSync } from 'node:fs';
import path from 'node:path';
import { auditExternalHosts, auditPublicArtifacts } from './lib/public-audit.mjs';

const strict = process.argv.includes('--strict');
const roots = ['public', 'src'];
if (existsSync(path.resolve('dist'))) roots.unshift('dist');

console.log('HD2Lab Research Hub — public artifact audit');
console.log(`scanning: ${roots.join(', ')}`);

const result = await auditPublicArtifacts({ roots });
const hosts = await auditExternalHosts({ roots: roots.filter((root) => root !== 'src') });

console.log(`files scanned: ${result.scanned}`);

for (const finding of result.findings) {
  console.error(`  ✕ [${finding.rule}] ${finding.file}:${finding.line} — ${finding.excerpt}`);
}
for (const finding of hosts.findings) {
  const stream = strict ? console.error : console.warn;
  stream(`  ${strict ? '✕' : '!'} [${finding.rule}] ${finding.file}:${finding.line} — ${finding.excerpt}`);
}

const failed = result.findings.length > 0 || (strict && hosts.findings.length > 0);
console.log(
  failed
    ? `FAIL — ${result.findings.length} sensitive finding(s), ${hosts.findings.length} external host(s)`
    : `PASS — no credentials, private URLs, internal addresses or local paths (${hosts.findings.length} external host warning(s))`
);
if (failed) process.exitCode = 1;
