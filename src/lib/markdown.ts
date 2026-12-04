/**
 * Markdown → sanitized HTML with KaTeX math (WS-04 / §8 Public Data Security).
 *
 * - KaTeX is bundled (no CDN) and only renders text we fetched from our own data.
 * - Markdown passes through DOMPurify; raw HTML in a report cannot inject
 *   scripts, event handlers or styles.
 * - Math syntax: `$...$` inline, `$$...$$` block.
 */
import DOMPurify from 'dompurify';
import katex from 'katex';
import { marked } from 'marked';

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

let configured = false;

/** DOMPurify exports an instance in a browser and a factory in a bare DOM-less import. */
const purifier = (() => {
  const candidate = DOMPurify as unknown as { sanitize?: unknown };
  if (typeof candidate.sanitize === 'function') return DOMPurify;
  return (DOMPurify as unknown as (host: Window) => typeof DOMPurify)(window);
})();

function configure(): void {
  if (configured) return;
  marked.use({
    gfm: true,
    breaks: true,
    extensions: [mathBlock, mathInline] as never[],
  });
  configured = true;
}

export function renderMarkdown(source: string): string {
  configure();
  const html = marked.parse(source, { async: false, gfm: true, breaks: true }) as string;
  return purifier.sanitize(html, {
    USE_PROFILES: { html: true, mathMl: true, svg: true },
    /* KaTeX keeps the TeX source in <annotation>; without it the source text
       would leak into the rendered formula. */
    ADD_TAGS: ['annotation', 'semantics'],
    ADD_ATTR: ['target', 'rel', 'aria-hidden', 'focusable', 'encoding'],
    FORBID_TAGS: ['style', 'form', 'input', 'textarea', 'select', 'button', 'iframe', 'object', 'embed', 'link', 'meta'],
  });
}
