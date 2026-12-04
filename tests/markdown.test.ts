// @vitest-environment jsdom
import { describe, expect, it } from 'vitest';
import { renderMarkdown } from '../src/lib/markdown';

describe('report rendering (WS-04, QA-16)', () => {
  it('renders markdown headings and tables', () => {
    const html = renderMarkdown('## Measurement\n\n| Axis | Value |\n| --- | --- |\n| Retrieval | N/A |');
    expect(html).toContain('<h2');
    expect(html).toContain('<table>');
    expect(html).toContain('N/A');
  });

  it('keeps single line breaks in report front-matter blocks', () => {
    const html = renderMarkdown('> **문서 유형**: Protocol\n> **리비전**: 0.1\n');
    expect(html).toContain('<br>');
    expect(html).toContain('Protocol');
    expect(html).toContain('0.1');
  });

  it('renders KaTeX for inline and display math', () => {
    const html = renderMarkdown('Inline $E = mc^2$ and display:\n\n$$\\tilde{m} = 100 \\cdot \\frac{m - L}{U - L}$$\n');
    expect(html).toContain('class="katex"');
    expect(html).toContain('katex-display');
    expect(html).not.toContain('math-error');
    /* the TeX source survives only inside KaTeX's MathML annotation */
    expect(html).toContain('annotation encoding="application/x-tex"');
  });

  it('strips scripts, event handlers and iframes from report HTML', () => {
    const html = renderMarkdown(
      ['Hi', '<script>alert(1)</script>', '<img src=x onerror="alert(2)">', '<iframe src="https://evil.example"></iframe>', '<a href="javascript:alert(3)">x</a>'].join(
        '\n\n',
      ),
    );
    expect(html).not.toContain('<script');
    expect(html).not.toContain('onerror');
    expect(html).not.toContain('<iframe');
    expect(html).not.toContain('javascript:');
  });
});
