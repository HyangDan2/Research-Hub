/**
 * Markdown → sanitized HTML + KaTeX math, matching the HD2Markdown Viewer
 * (PKPilot0008 @ df7c379) render contract as closely as the bundled stack allows:
 *
 * - GFM tables, strikethrough, autolinks and `- [ ]` task lists (checkbox)
 * - YAML frontmatter parsed out of the body and returned as structured data
 * - stable heading ids for the document TOC
 * - fenced code blocks with a language badge and bundled highlight.js colours
 * - relative images resolved against the document that carries them
 * - DOMPurify on every render; KaTeX stays bundled (no CDN, no raw HTML trust)
 *
 * The viewer uses markdown-it; the diff matrix in docs/QA_HF02.md lists what
 * that changes (linkify defaults, typographer, HTML passthrough).
 */
import DOMPurify from 'dompurify';
import katex from 'katex';
import { marked } from 'marked';
import hljs from 'highlight.js/lib/core';
import bash from 'highlight.js/lib/languages/bash';
import css from 'highlight.js/lib/languages/css';
import diff from 'highlight.js/lib/languages/diff';
import ini from 'highlight.js/lib/languages/ini';
import javascript from 'highlight.js/lib/languages/javascript';
import json from 'highlight.js/lib/languages/json';
import python from 'highlight.js/lib/languages/python';
import shell from 'highlight.js/lib/languages/shell';
import typescript from 'highlight.js/lib/languages/typescript';
import xml from 'highlight.js/lib/languages/xml';
import yaml from 'highlight.js/lib/languages/yaml';

hljs.registerLanguage('bash', bash);
hljs.registerLanguage('sh', bash);
hljs.registerLanguage('shell', shell);
hljs.registerLanguage('css', css);
hljs.registerLanguage('diff', diff);
hljs.registerLanguage('ini', ini);
hljs.registerLanguage('toml', ini);
hljs.registerLanguage('javascript', javascript);
hljs.registerLanguage('js', javascript);
hljs.registerLanguage('json', json);
hljs.registerLanguage('python', python);
hljs.registerLanguage('py', python);
hljs.registerLanguage('typescript', typescript);
hljs.registerLanguage('ts', typescript);
hljs.registerLanguage('xml', xml);
hljs.registerLanguage('html', xml);
hljs.registerLanguage('yaml', yaml);
hljs.registerLanguage('yml', yaml);

export interface OutlineItem {
  id: string;
  level: number;
  text: string;
}

export interface MarkdownDocument {
  html: string;
  headings: OutlineItem[];
  frontmatter: Record<string, string | string[]> | null;
}

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderTex(tex: string, displayMode: boolean): string {
  try {
    return katex.renderToString(tex, {
      displayMode,
      throwOnError: false,
      strict: 'ignore',
      output: 'htmlAndMathml',
      trust: false,
    });
  } catch {
    return `<code class="math-error">${escapeHtml(tex)}</code>`;
  }
}

const mathBlock = {
  name: 'mathBlock',
  level: 'block',
  start(src: string) {
    const index = src.indexOf('$$');
    return index < 0 ? undefined : index;
  },
  tokenizer(src: string) {
    const match = /^\$\$([\s\S]+?)\$\$(?:\n+|$)/.exec(src);
    if (!match) return undefined;
    return { type: 'mathBlock', raw: match[0], text: match[1].trim() };
  },
  renderer(token: { text: string }) {
    return renderTex(token.text, true);
  },
};

const mathInline = {
  name: 'mathInline',
  level: 'inline',
  start(src: string) {
    const index = src.indexOf('$');
    return index < 0 ? undefined : index;
  },
  tokenizer(src: string) {
    const match = /^\$([^$\n]+?)\$/.exec(src);
    if (!match) return undefined;
    return { type: 'mathInline', raw: match[0], text: match[1] };
  },
  renderer(token: { text: string }) {
    return renderTex(token.text, false);
  },
};

/** The viewer's `slug()`: lower-case, keeps Hangul, one hyphen between words. */
/** 제목에서 TOC·anchor id로 쓰는 순수 텍스트를 얻는다. marked의 inline 렌더 결과는
 *  HTML이라 태그를 지운 뒤 `&amp;` 같은 엔티티도 되돌려야 목차에 `&amp;`가 보이지 않는다. */
function decodeHeadingText(html: string): string {
  return html
    .replace(/<[^>]+>/g, '')
    .replace(/&(amp|lt|gt|quot|apos|#39|#x27);/gi, (entity) =>
      entity.toLowerCase() === '&amp;'
        ? '&'
        : entity.toLowerCase() === '&lt;'
          ? '<'
          : entity.toLowerCase() === '&gt;'
            ? '>'
            : entity.toLowerCase() === '&quot;'
              ? '"'
              : "'",
    )
    .replace(/&#(\d+);/g, (_, code: string) => String.fromCodePoint(Number(code)))
    .trim();
}

export function slugifyHeading(text: string): string {
  return (
    text
      .toLowerCase()
      .trim()
      .replace(/[^\w가-힣\s-]/g, '')
      .replace(/\s+/g, '-')
      .replace(/-{2,}/g, '-')
      .slice(0, 60) || 'section'
  );
}

/** YAML frontmatter (viewer-compatible subset: scalars and inline lists). */
export function parseFrontmatter(text: string): {
  frontmatter: Record<string, string | string[]> | null;
  body: string;
} {
  const match = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(text);
  if (!match) return { frontmatter: null, body: text };
  const data: Record<string, string | string[]> = {};
  for (const line of match[1].split(/\r?\n/)) {
    const hit = /^([A-Za-z0-9_-]+)\s*:\s*(.*)$/.exec(line);
    if (!hit) continue;
    let value = hit[2].trim();
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
      value = value.slice(1, -1);
    }
    data[hit[1]] = /^\[.*\]$/.test(value)
      ? value
          .slice(1, -1)
          .split(',')
          .map((item) => item.trim().replace(/^["']|["']$/g, ''))
          .filter(Boolean)
      : value;
  }
  return { frontmatter: data, body: text.slice(match[0].length) };
}

/** `posts/doc.md` + `../assets/a.png` → `assets/a.png` (folder-relative). */
export function resolveRelativeAsset(docPath: string, src: string): string {
  const raw = String(src ?? '').trim();
  if (!raw || /^[a-z][a-z0-9+.-]*:/i.test(raw) || raw.startsWith('//') || raw.startsWith('#')) return raw;
  const clean = raw.replace(/[?#].*$/, '');
  const docDir = docPath.includes('/') ? docPath.slice(0, docPath.lastIndexOf('/')) : '';
  const leadingSlash = clean.startsWith('/');
  const segments = (leadingSlash ? clean.slice(1) : `${docDir}/${clean}`).split('/');
  const stack: string[] = [];
  for (const segment of segments) {
    if (!segment || segment === '.') continue;
    if (segment === '..') {
      stack.pop();
      continue;
    }
    stack.push(segment);
  }
  return stack.join('/');
}

let configured = false;
let hooksInstalled = false;

/** DOMPurify exports an instance in a browser and a factory in a bare DOM-less import. */
const purifier = (() => {
  const candidate = DOMPurify as unknown as { sanitize?: unknown };
  if (typeof candidate.sanitize === 'function') return DOMPurify;
  return (DOMPurify as unknown as (host: Window) => typeof DOMPurify)(window);
})();

/** Only a disabled task checkbox may survive sanitizing (viewer parity). */
function installHooks(): void {
  if (hooksInstalled) return;
  hooksInstalled = true;
  const withHooks = purifier as unknown as {
    addHook: (name: string, hook: (node: Element) => void) => void;
  };
  withHooks.addHook('afterSanitizeAttributes', (node) => {
    if (node.tagName !== 'INPUT') return;
    if (node.getAttribute('type') !== 'checkbox') {
      node.remove();
      return;
    }
    node.setAttribute('disabled', '');
    node.setAttribute('aria-hidden', 'true');
  });
}

interface RenderContext {
  headings: OutlineItem[];
  used: Set<string>;
  docPath: string;
}

let context: RenderContext = { headings: [], used: new Set(), docPath: '' };

function configure(): void {
  if (configured) return;
  const assetBase = (import.meta.env?.BASE_URL ?? '/').replace(/\/?$/, '/');

  marked.use({
    gfm: true,
    breaks: true,
    extensions: [mathBlock, mathInline] as never[],
    renderer: {
      /* Raw HTML in a Markdown file is shown as literal text, never as markup
         (documents are curated by us and never need embedded HTML). */
      html(token: { text?: string }) {
        return escapeHtml(token.text ?? '');
      },
      heading({ tokens, depth }) {
        const text = decodeHeadingText(this.parser.parseInline(tokens));
        let id = slugifyHeading(text);
        let candidate = id;
        let index = 2;
        while (context.used.has(candidate)) candidate = `${id}-${index++}`;
        context.used.add(candidate);
        context.headings.push({ id: candidate, level: depth, text: text.trim() });
        return `<h${depth} id="${candidate}">${this.parser.parseInline(tokens)}</h${depth}>\n`;
      },
      list(token) {
        const items = token.items
          .map((item) => {
            const html = this.listitem(item);
            return item.task ? html.replace('<li>', '<li class="task-item">') : html;
          })
          .join('');
        const tag = token.ordered ? 'ol' : 'ul';
        const className = token.items.some((item) => item.task) ? ' class="task-list"' : '';
        const start = token.ordered && token.start !== 1 ? ` start="${token.start}"` : '';
        return `<${tag}${className}${start}>\n${items}</${tag}>\n`;
      },
      table(token) {
        const head = `<thead><tr>${token.header
          .map((cell, index) => `<th${token.align[index] ? ` class="align-${token.align[index]}"` : ''}>${this.parser.parseInline(cell.tokens)}</th>`)
          .join('')}</tr></thead>`;
        const body = `<tbody>${token.rows
          .map(
            (row) =>
              `<tr>${row
                .map(
                  (cell, index) =>
                    `<td${token.align[index] ? ` class="align-${token.align[index]}"` : ''}>${this.parser.parseInline(cell.tokens)}</td>`,
                )
                .join('')}</tr>`,
          )
          .join('')}</tbody>`;
        return `<div class="table-wrap"><table>${head}${body}</table></div>\n`;
      },
      code({ text, lang }) {
        const language = String(lang ?? '').trim().toLowerCase();
        let inner: string;
        if (language && hljs.getLanguage(language)) {
          try {
            inner = hljs.highlight(text, { language, ignoreIllegals: true }).value;
          } catch {
            inner = escapeHtml(text);
          }
        } else {
          inner = escapeHtml(text);
        }
        const label = escapeHtml(language || 'text');
        /* Viewer parity (PKPilot0008): a header bar carries the language badge
           and a one-click copy button; the pre itself only scrolls inside. */
        return `<div class="md-code"><div class="md-code-head"><span class="md-code-lang">${label}</span><button type="button" class="md-copy" data-copy="true" aria-label="코드 복사">복사</button></div><pre class="code-block" data-lang="${label}"><code class="hljs language-${label}">${inner}</code></pre></div>\n`;
      },
      image({ href, title, text }) {
        const resolved = resolveRelativeAsset(context.docPath, href);
        const absolute = /^[a-z][a-z0-9+.-]*:/i.test(resolved) || resolved.startsWith('//') || resolved.startsWith('#')
          ? resolved
          : `${assetBase}data/${resolved}`;
        return `<img src="${escapeHtml(absolute)}" alt="${escapeHtml(text ?? '')}"${
          title ? ` title="${escapeHtml(title)}"` : ''
        } loading="lazy">`;
      },
      link({ href, title, tokens }) {
        const text = this.parser.parseInline(tokens);
        const external = /^https?:/i.test(href);
        return `<a href="${escapeHtml(href)}"${title ? ` title="${escapeHtml(title)}"` : ''}${
          external ? ' target="_blank" rel="noopener noreferrer"' : ''
        }>${text}</a>`;
      },
    },
  });
  configured = true;
}

export function renderMarkdownDocument(
  source: string,
  options: { docPath?: string } = {},
): MarkdownDocument {
  configure();
  installHooks();
  const { frontmatter, body } = parseFrontmatter(source);
  const previous = context;
  context = { headings: [], used: new Set(), docPath: options.docPath ?? '' };
  try {
    const html = marked.parse(body, { async: false, gfm: true, breaks: true }) as string;
    const clean = purifier.sanitize(html, {
      USE_PROFILES: { html: true, mathMl: true, svg: true },
      /* KaTeX keeps the TeX source in <annotation>; without it the source text
         would leak into the rendered formula. */
      ADD_TAGS: ['annotation', 'semantics', 'input'],
      ADD_ATTR: ['target', 'rel', 'aria-hidden', 'aria-label', 'focusable', 'encoding', 'id', 'checked', 'disabled', 'loading', 'type', 'data-copy'],
      FORBID_TAGS: ['style', 'form', 'textarea', 'select', 'iframe', 'object', 'embed', 'link', 'meta'],
    });
    return { html: clean, headings: context.headings, frontmatter };
  } finally {
    context = previous;
  }
}

export function renderMarkdown(source: string, options: { docPath?: string } = {}): string {
  return renderMarkdownDocument(source, options).html;
}
