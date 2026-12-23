/** @vitest-environment happy-dom */
import { describe, expect, it } from 'vitest';
import { renderMarkdownDocument, slugifyHeading } from '../src/lib/markdown';

const SAMPLE = `# 아키텍처 요약

한 문단입니다. **굵게**와 \`인라인 코드\`가 있습니다.

## 한눈에 보기

| 제품 | 목적 |
| --- | --- |
| **HDAI** | 데스크톱 에이전트 |
| **CHAI** | 에이전트 런타임 |

## 함께 지키는 원칙

- [x] 실측하지 않은 수치는 표시하지 않습니다.
- [ ] 남은 품질 항목은 백로그로 분리합니다.
  - [x] 하위 항목

\`\`\`bash
echo "hello"
\`\`\`

<script>alert('xss')</script>
`;

describe('markdown renderer (viewer parity)', () => {
  const rendered = renderMarkdownDocument(SAMPLE);

  it('builds heading ids and an outline', () => {
    expect(slugifyHeading('한눈에 보기')).toBe('한눈에-보기');
    expect(rendered.html).toContain('<h2 id="한눈에-보기">');
    expect(rendered.headings.map((heading) => heading.text)).toEqual(['아키텍처 요약', '한눈에 보기', '함께 지키는 원칙']);
  });

  it('renders task lists as block items with disabled checkboxes', () => {
    expect(rendered.html).toContain('class="task-list"');
    expect(rendered.html).toContain('class="task-item"');
    expect(rendered.html).toMatch(/<input[^>]*type="checkbox"[^>]*>/);
    expect(rendered.html).toMatch(/<input[^>]*disabled=""[^>]*>/);
    expect(rendered.html).not.toContain('<script');
  });

  it('wraps tables in a horizontal scroll wrapper', () => {
    expect(rendered.html).toContain('<div class="table-wrap"><table>');
    expect(rendered.html).toContain('<th>제품</th>');
  });

  it('wraps code blocks with a language badge and a copy button', () => {
    expect(rendered.html).toContain('class="md-code"');
    expect(rendered.html).toContain('class="md-code-lang">bash<');
    expect(rendered.html).toContain('class="md-copy"');
    expect(rendered.html).toContain('data-copy="true"');
    expect(rendered.html).toMatch(/<pre class="code-block" data-lang="bash">/);
    expect(rendered.html).toContain('hljs language-bash');
  });

  it('resolves relative images against the document path', () => {
    const doc = renderMarkdownDocument('![그림](../assets/a.png)', { docPath: 'docs/guide.md' });
    expect(doc.html).toContain('src="/data/assets/a.png"');
  });
});
