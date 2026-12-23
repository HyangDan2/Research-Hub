import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { RULES, auditPublicArtifacts } from '../scripts/lib/public-audit.mjs';

const ROOT = path.resolve(__dirname, '..');

function rule(id: string) {
  const found = RULES.find((item: { id: string }) => item.id === id);
  if (!found) throw new Error(`missing rule ${id}`);
  return found;
}

describe('public artifact audit rules', () => {
  it('detects tokens, private hosts, internal addresses and local paths', () => {
    expect(rule('github-token').pattern.test('ghp_abcdefghijklmnopqrstuvwxyz0123')).toBe(true);
    expect(rule('openai-style-key').pattern.test('sk-abcdefghijklmnopqrstuvwx1234')).toBe(true);
    expect(rule('private-network').pattern.test('http://192.168.1.20:8080')).toBe(true);
    expect(rule('private-network').pattern.test('http://10.0.0.5/')).toBe(true);
    expect(rule('private-host').pattern.test('https://hidden.duckdns.org/')).toBe(true);
    expect(rule('local-path').pattern.test('/Users/someone/project/file.txt')).toBe(true);
    expect(rule('loopback').pattern.test('http://127.0.0.1:8767')).toBe(true);
  });

  it('leaves ordinary public copy alone', () => {
    expect(rule('github-token').pattern.test('HDAI · CHAI · MicroAgent 진행현황판')).toBe(false);
    expect(rule('private-network').pattern.test('버전 2026.12.23')).toBe(false);
    expect(rule('private-host').pattern.test('https://hyangdan2.github.io/Research-Hub/')).toBe(false);
  });

  it('published data and source carry no sensitive findings', async () => {
    const result = await auditPublicArtifacts({ roots: ['public/data', 'src'] });
    expect(result.findings.map((item: { rule: string; file: string; line: number }) => `${item.rule}@${item.file}:${item.line}`)).toEqual([]);
    expect(result.scanned).toBeGreaterThan(10);
  });

  it('workspace path is rooted correctly', () => {
    expect(ROOT.length).toBeGreaterThan(0);
  });
});
