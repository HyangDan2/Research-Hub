// @vitest-environment jsdom
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { boundedPageSize, pageInfo, pageSlice, PAGE_SIZE } from '../src/lib/pagination';
import { sortLatestFirst, toTimestamp, updatedLabel } from '../src/lib/collection';
import { parseFrontmatter, renderMarkdown, renderMarkdownDocument, resolveRelativeAsset } from '../src/lib/markdown';
import {
  bundleSlug,
  matchBundleAsset,
  matchBundleDocument,
  parseBundlePath,
  viewerOpenUrl,
} from '../src/domain/viewerBundle';
import { PublicationIndexSchema, ResearchSchema, EvidenceIndexSchema } from '../src/domain/schema';

describe('WP-05 pagination contract', () => {
  it('never renders more than ten rows and labels the range', () => {
    expect(PAGE_SIZE).toBe(10);
    const info = pageInfo(37, 0);
    expect(info).toMatchObject({ page: 0, pages: 4, start: 1, end: 10, label: '1–10 of 37' });
    expect(pageInfo(37, 3).label).toBe('31–37 of 37');
    expect(pageInfo(0, 0).label).toBe('0 of 0');
    expect(pageInfo(1, 0).label).toBe('1–1 of 1');
    expect(pageInfo(10, 0).pages).toBe(1);
    expect(pageInfo(11, 0).pages).toBe(2);
  });

  it('clamps an out-of-range page instead of rendering an empty page', () => {
    expect(pageInfo(25, 9).page).toBe(2);
    expect(pageSlice([1, 2, 3], 7)).toEqual([1, 2, 3].slice(0, 3));
  });

  it('keeps every boundary dataset within the page size', () => {
    for (const total of [0, 1, 10, 11, 25, 100]) {
      const rows = Array.from({ length: total }, (_, index) => index);
      const pages = pageInfo(total, 0).pages;
      for (let page = 0; page < pages; page += 1) {
        const slice = pageSlice(rows, page);
        expect(slice.length).toBeLessThanOrEqual(10);
      }
      expect(pageInfo(total, rows.length).total).toBe(total);
    }
  });

  it('caps a caller-supplied page size at ten', () => {
    expect(boundedPageSize(50)).toBe(10);
    expect(boundedPageSize(0)).toBe(10);
    expect(boundedPageSize(4)).toBe(4);
  });
});

describe('WP-84 latest-first ordering', () => {
  const items = [
    { id: 'B', updatedAt: '2026-12-08' },
    { id: 'A', updatedAt: '2026-12-09T10:00:00Z' },
    { id: 'C', updatedAt: null },
    { id: 'D', updatedAt: '2026-12-08' },
  ];

  it('sorts by updatedAt descending, ties by id, missing last', () => {
    const sorted = sortLatestFirst(items, (item) => item.updatedAt, (item) => item.id);
    expect(sorted.map((item) => item.id)).toEqual(['A', 'B', 'D', 'C']);
    expect(items.map((item) => item.id)).toEqual(['B', 'A', 'C', 'D']);
  });

  it('labels a missing date Unknown, never the current clock', () => {
    expect(updatedLabel(null)).toBe('Unknown');
    expect(updatedLabel(undefined)).toBe('Unknown');
    expect(updatedLabel('2026-12-09T17:09:17Z')).toBe('2026-12-09');
  });

  it('reads date-only and offset date-times as ISO 8601', () => {
    expect(toTimestamp('2026-12-09')).toBe(Date.parse('2026-12-09T00:00:00Z'));
    expect(toTimestamp('2026-12-09T17:09:17+09:00')).toBe(Date.parse('2026-12-09T17:09:17+09:00'));
    expect(toTimestamp('09/12/2026')).toBeNull();
  });
});

describe('WP-06 last updated data contract', () => {
  const dataDir = path.join(process.cwd(), 'public/data');

  it('every published research carries createdAt, updatedAt and revision', () => {
    for (const dir of ['R-001-HDAI', 'R-004-CHAI']) {
      const research = ResearchSchema.parse(JSON.parse(readFileSync(path.join(dataDir, 'research', dir, 'research.json'), 'utf8')));
      expect(research.createdAt).toBeTruthy();
      expect(research.updatedAt).toBeTruthy();
      expect(research.revision).toBeTruthy();
      expect(Number.isNaN(Date.parse(research.updatedAt))).toBe(false);
    }
  });

  it('every publication carries publishedAt and updatedAt without losing its ids', () => {
    for (const dir of ['R-001-HDAI', 'R-004-CHAI']) {
      const index = PublicationIndexSchema.parse(
        JSON.parse(readFileSync(path.join(dataDir, 'research', dir, 'publications/publications.json'), 'utf8')),
      );
      for (const publication of index.publications) {
        expect(publication.publishedAt.slice(0, 10)).toBe(publication.date);
        expect(Number.isNaN(Date.parse(publication.updatedAt))).toBe(false);
        expect(publication.revision).toBeTruthy();
      }
    }
  });

  it('keeps evidence references intact after the migration', () => {
    const evidence = EvidenceIndexSchema.parse(
      JSON.parse(readFileSync(path.join(dataDir, 'research/R-004-CHAI/evidence/evidence.json'), 'utf8')),
    );
    expect(evidence.experiments.length).toBeGreaterThan(0);
    expect(evidence.artifacts.every((artifact) => artifact.sha256.length === 64)).toBe(true);
  });
});

describe('WP-07 markdown compatibility (viewer contract)', () => {
  it('renders GFM tables in a scrollable wrapper', () => {
    const html = renderMarkdown('| A | B |\n| --- | --- |\n| 1 | 2 |');
    expect(html).toContain('class="table-wrap"');
    expect(html).toContain('<table>');
  });

  it('renders task list checkboxes as disabled inputs', () => {
    const html = renderMarkdown('- [x] done\n- [ ] open');
    expect(html).toContain('type="checkbox"');
    expect(html).toContain('checked');
    expect(html).toContain('disabled');
    expect(html).toContain('task-list');
  });

  it('gives headings stable ids and returns a TOC outline', () => {
    const rendered = renderMarkdownDocument('# 결론\n\n## 1. 만든 것\n\n### 사전 릴리스');
    expect(rendered.html).toContain('<h1 id="결론">');
    expect(rendered.html).toContain('<h2 id="1-만든-것">');
    expect(rendered.headings.map((heading) => heading.id)).toEqual(['결론', '1-만든-것', '사전-릴리스']);
  });

  it('de-duplicates repeated heading text', () => {
    const rendered = renderMarkdownDocument('## 한계\n\n## 한계');
    expect(rendered.headings.map((heading) => heading.id)).toEqual(['한계', '한계-2']);
  });

  it('renders fenced code with a language badge and highlighting', () => {
    const html = renderMarkdown('```json\n{"a": 1}\n```');
    expect(html).toContain('data-lang="json"');
    expect(html).toContain('class="hljs language-json"');
  });

  it('parses YAML frontmatter out of the body', () => {
    const parsed = parseFrontmatter('---\ntitle: "Report"\ntags: [a, b]\n---\n# Body');
    expect(parsed.frontmatter).toEqual({ title: 'Report', tags: ['a', 'b'] });
    expect(parsed.body.trim()).toBe('# Body');
  });

  it('resolves relative images against the document folder', () => {
    expect(resolveRelativeAsset('research/R-004-CHAI/publications/PR-006.md', '../assets/shot.png')).toBe(
      'research/R-004-CHAI/assets/shot.png',
    );
    expect(resolveRelativeAsset('research/R-004-CHAI/publications/PR-006.md', '/assets/a.png')).toBe('assets/a.png');
    expect(resolveRelativeAsset('x/y.md', 'https://cdn.example/a.png')).toBe('https://cdn.example/a.png');
    const html = renderMarkdown('![shot](../assets/shot.png)', { docPath: 'research/R/a/doc.md' });
    expect(html).toContain('src="/data/research/R/assets/shot.png"');
  });

  it('keeps Unicode and Korean text intact', () => {
    const html = renderMarkdown('한글 · Ω · 你好 · émoji ✅');
    expect(html).toContain('한글');
    expect(html).toContain('✅');
  });

  it('still sanitizes scripts, handlers and non-checkbox inputs', () => {
    const html = renderMarkdown('<script>alert(1)</script><img src=x onerror="alert(2)"><input type="text" value="x">');
    expect(html).not.toContain('<script');
    expect(html).not.toContain('onerror');
    expect(html).not.toContain('type="text"');
  });
});

describe('WP-07 export bundle adapter', () => {
  it('parses the viewer post and asset names', () => {
    expect(parseBundlePath('posts/PR-006-report-9f86d081.md')).toEqual({
      kind: 'post',
      name: 'PR-006-report-9f86d081.md',
      slug: 'PR-006-report',
      hash8: '9f86d081',
    });
    expect(parseBundlePath('assets/9f86d081884c.png')).toEqual({
      kind: 'asset',
      name: '9f86d081884c.png',
      hash12: '9f86d081884c',
      ext: 'png',
    });
    expect(parseBundlePath('research/R-001/research.json').kind).toBe('other');
  });

  it('maps a bundle post back to the existing publication without moving files', () => {
    const documents = [{ id: 'PR-006', title: 'CHAI Phase 4', file: 'PR-006-CHAI-Phase4-Productization.md' }];
    const path = `posts/${bundleSlug('PR-006')}-deadbeef.md`;
    expect(matchBundleDocument(documents, path)?.id).toBe('PR-006');
    expect(matchBundleDocument(documents, path, 'deadbeef00'.padEnd(64, '0'))?.id).toBe('PR-006');
    expect(matchBundleDocument(documents, path, 'ffffffff'.padEnd(64, '0'))).toBeUndefined();
  });

  it('maps an asset hash back to the evidence artifact', () => {
    const assets = [
      {
        id: 'EV-008',
        sha256: '9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08',
        path: 'evidence/artifacts/shot.png',
      },
    ];
    expect(matchBundleAsset(assets, 'assets/9f86d081884c.png')?.id).toBe('EV-008');
    expect(matchBundleAsset(assets, 'assets/ffffffffffff.png')).toBeUndefined();
  });

  it('builds the ?url= viewer link on the published subpath', () => {
    const url = viewerOpenUrl('https://hyangdan2.github.io', '/Research-Hub/', 'research/R-004-CHAI/publications/PR-007.md');
    expect(url.startsWith('https://hyangdan2.github.io/PKPilot0008/?url=')).toBe(true);
    expect(decodeURIComponent(url.split('?url=')[1])).toBe(
      'https://hyangdan2.github.io/Research-Hub/data/research/R-004-CHAI/publications/PR-007.md',
    );
  });
});
