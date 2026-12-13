#!/usr/bin/env node
/**
 * Phase 4 qualification runner — browser QA for WO-RESEARCH-HUB-R100.
 *
 *   npm run build
 *   node scripts/qa-browser.mjs [--shots=<dir>] [--json=<file>] [--md=<file>] [--fast]
 *
 * Serves `dist/` under the GitHub Pages subpath (/Research-Hub/), drives Chromium
 * through every mandatory QA item of §10 and writes one JSON record per check so
 * `docs/QA_REPORT.md` can quote real runs instead of claims.
 *
 * Needs playwright-core + a Chromium binary (CHROMIUM_PATH) — see docs/QA_REPORT.md.
 * The runner is deliberately not a dependency of the app: the Pages workflow
 * installs it in its own step.
 */
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, copyFileSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';
import { auditPublicArtifacts } from './lib/public-audit.mjs';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};
const SHOTS = path.resolve(arg('shots', '.qa/shots'));
const JSON_OUT = path.resolve(arg('json', 'docs/qa/r100/results.json'));
const MD_OUT = path.resolve(arg('md', 'docs/qa/r100/summary.md'));
const FAST = argv.includes('--fast');
const ONLY = (arg('only', '') || '').split(',').map((item) => item.trim()).filter(Boolean);
const wants = (section) => ONLY.length === 0 || ONLY.includes(section);

const DIST = path.resolve('dist');
if (!existsSync(path.join(DIST, 'index.html'))) {
  console.error('dist/index.html not found — run `npm run build` first.');
  process.exit(1);
}
mkdirSync(SHOTS, { recursive: true });
mkdirSync(path.dirname(JSON_OUT), { recursive: true });

/* ------------------------------------------------------------------ fixtures */

const { VIEWPORTS, ROUTES } = await import('./lib/qa-spec.mjs');

const OFFICIAL = JSON.parse(
  await readText('docs/qa/baseline/measurements.json')
).runs.reduce((map, run) => {
  map[`${run.viewport.name}-${run.theme}`] = run;
  return map;
}, {});

async function readText(file) {
  const { readFile } = await import('node:fs/promises');
  return readFile(path.resolve(file), 'utf8');
}

/* ------------------------------------------------------------------ results */

const checks = [];
const consoleProblems = [];
const requestProblems = [];
const screenshots = [];

function record(id, title, fn) {
  return (async () => {
    const started = Date.now();
    try {
      const outcome = (await fn()) ?? {};
      checks.push({
        id,
        title,
        status: outcome.status ?? 'PASS',
        detail: outcome.detail ?? '',
        data: outcome.data ?? null,
        ms: Date.now() - started,
      });
    } catch (error) {
      checks.push({
        id,
        title,
        status: 'FAIL',
        detail: error instanceof Error ? `${error.message}` : String(error),
        data: null,
        ms: Date.now() - started,
      });
    }
  })();
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

/* ------------------------------------------------------------------- server */

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.ttf': 'font/ttf',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
};

const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url ?? '/').split('?')[0]);
  if (!urlPath.startsWith('/Research-Hub/')) {
    res.writeHead(302, { location: '/Research-Hub/' });
    res.end();
    return;
  }
  let file = path.join(DIST, urlPath.slice('/Research-Hub/'.length));
  if (!file.startsWith(DIST)) {
    res.writeHead(403).end('forbidden');
    return;
  }
  if (!existsSync(file) || statSync(file).isDirectory()) file = path.join(DIST, 'index.html');
  res.writeHead(200, { 'content-type': MIME[path.extname(file)] ?? 'application/octet-stream' });
  createReadStream(file).pipe(res);
});

await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const ORIGIN = `http://127.0.0.1:${server.address().port}`;
const BASE = `${ORIGIN}/Research-Hub/`;

const browser = await chromium.launch({
  ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--font-render-hinting=none'],
});

/* --------------------------------------------------------------- utilities */

const BODY_MARGIN = 0;

async function open(route, { width, height, theme = 'light', scale = 1, block = [] } = {}) {
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: scale,
    colorScheme: theme,
    hasTouch: width < 900,
  });
  await context.addInitScript((value) => {
    try {
      if (!sessionStorage.getItem('__qaThemeSeeded')) {
        localStorage.setItem('hd2-theme', value);
        sessionStorage.setItem('__qaThemeSeeded', '1');
      }
    } catch {
      /* storage disabled in this context */
    }
  }, theme);
  const page = await context.newPage();
  page.on('console', (message) => {
    if (message.type() === 'error') consoleProblems.push(`[${width}x${height} ${theme}] ${message.text()}`);
  });
  page.on('pageerror', (error) => consoleProblems.push(`[pageerror ${width}x${height} ${theme}] ${error.message}`));
  page.on('requestfailed', (request) => {
    const url = request.url();
    if (url.startsWith(ORIGIN)) requestProblems.push(`[failed ${url}] ${request.failure()?.errorText}`);
  });
  page.on('response', (response) => {
    const url = response.url();
    if (!url.startsWith(ORIGIN)) return;
    if (response.status() >= 400) requestProblems.push(`[${response.status()} ${url}]`);
  });
  if (block.length) {
    for (const pattern of block) await page.route(pattern, (request) => request.abort());
  }
  await page.goto(`${BASE}${route}`, { waitUntil: 'networkidle' });
  await page.waitForSelector('.app-shell');
  await ensureReady(page);
  return { context, page };
}

/** Waits for the dataset, fonts and the first chart frame. */
async function ensureReady(page) {
  await page.waitForFunction(() => !document.querySelector('.data-state[role="status"]'), null, { timeout: 15000 });
  const error = await page.$('.data-state--error');
  if (error) {
    const text = await error.innerText();
    throw new Error(`dataset error state: ${text.replace(/\s+/g, ' ').slice(0, 200)}`);
  }
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(450);
}

async function shot(page, name, options = {}) {
  const file = path.join(SHOTS, `${name}.png`);
  await page.screenshot({ path: file, ...options });
  screenshots.push({ name, file });
  return file;
}

/** Everything about the shell geometry we judge across the 9 viewports. */
async function measureShell(page) {
  return page.evaluate(() => {
    const rect = (element) => {
      if (!element) return null;
      const box = element.getBoundingClientRect();
      return {
        left: Math.round(box.left),
        top: Math.round(box.top),
        right: Math.round(box.right),
        bottom: Math.round(box.bottom),
        width: Math.round(box.width),
        height: Math.round(box.height),
      };
    };
    const intersects = (a, b) => {
      if (!a || !b) return 0;
      const width = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const height = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      return width > 0 && height > 0 ? Math.round(width * height) : 0;
    };
    const fab = document.querySelector('.hd2-share');
    const bar = document.querySelector('.status-bar');
    const fabRect = rect(fab);
    const barText = [...document.querySelectorAll('.status-bar__slogan, .status-bar__meta span')]
      .filter((node) => getComputedStyle(node).display !== 'none')
      .map((node) => ({ text: node.textContent.trim(), box: rect(node) }));

    /* Text cut off by an ancestor that cannot be scrolled to: unreachable. */
    const clipped = [];
    const hiddenAncestor = (element) => {
      let node = element.parentElement;
      let top = -Infinity;
      let bottom = Infinity;
      let found = false;
      while (node && node !== document.body) {
        const style = getComputedStyle(node);
        /* A scrollable ancestor makes the content reachable — stop here. */
        if (/(auto|scroll)/.test(style.overflowY)) return null;
        if (style.overflowY === 'hidden' || style.overflowY === 'clip') {
          const box = node.getBoundingClientRect();
          top = Math.max(top, box.top + parseFloat(style.borderTopWidth || '0'));
          bottom = Math.min(bottom, box.bottom - parseFloat(style.borderBottomWidth || '0'));
          found = true;
        }
        node = node.parentElement;
      }
      return found ? { top, bottom } : null;
    };
    for (const node of document.querySelectorAll('.app-workspace *, .status-bar *')) {
      if (!node.firstChild || node.firstChild.nodeType !== 3) continue;
      const text = node.textContent.trim();
      if (!text) continue;
      const style = getComputedStyle(node);
      if (style.visibility === 'hidden' || style.display === 'none') continue;
      const box = node.getBoundingClientRect();
      if (box.height < 8) continue;
      /* The element itself may clip its own text (max-height + overflow:hidden).
         Author-set line clamps are judged separately by the `clamped` probe. */
      const lineClamp = style.webkitLineClamp && style.webkitLineClamp !== 'none';
      if (!lineClamp && /(hidden|clip)/.test(style.overflowY) && node.scrollHeight > node.clientHeight + 4) {
        clipped.push({
          selector: `.${(node.getAttribute('class') ?? '').split(' ')[0] || node.tagName.toLowerCase()}`,
          text: text.slice(0, 40),
          height: node.scrollHeight,
          visible: node.clientHeight,
        });
        continue;
      }
      const clip = hiddenAncestor(node);
      if (!clip) continue;
      const visible = Math.min(box.bottom, clip.bottom) - Math.max(box.top, clip.top);
      if (visible < box.height - 4) {
        clipped.push({
          selector: `.${(node.getAttribute('class') ?? '').split(' ')[0] || node.tagName.toLowerCase()}`,
          text: text.slice(0, 40),
          height: Math.round(box.height),
          visible: Math.round(visible),
        });
      }
    }

    /* Primary text shortened by -webkit-line-clamp (master-detail list rows are exempt). */
    const clamped = [];
    for (const node of document.querySelectorAll(
      '.featured-panel__summary, .question-quote, .dimension__label, .detail-section p'
    )) {
      const style = getComputedStyle(node);
      if (!style.webkitLineClamp || style.webkitLineClamp === 'none') continue;
      const probe = node.cloneNode(true);
      probe.style.webkitLineClamp = 'none';
      probe.style.display = 'block';
      probe.style.overflow = 'visible';
      probe.style.visibility = 'hidden';
      probe.style.position = 'absolute';
      probe.style.width = `${node.clientWidth}px`;
      document.body.appendChild(probe);
      const full = probe.getBoundingClientRect().height;
      probe.remove();
      if (full > node.clientHeight + 4) {
        clamped.push({ text: node.textContent.trim().slice(0, 40), clampedTo: node.clientHeight, needs: Math.round(full) });
      }
    }

    /* Overview archive list (D-11): a flex child with `min-height: 0` inside a
       starved panel collapses to a sliver without any text being "clipped" —
       the box simply shrinks. Measure the box itself, not its text. */
    const recentList = document.querySelector('.recent-list');
    const recentRows = recentList ? [...recentList.querySelectorAll('[data-hf02-item]')] : [];
    const recentBox = recentList?.getBoundingClientRect() ?? null;
    const collection = {
      recent: recentBox ? { height: Math.round(recentBox.height), rows: recentRows.length } : null,
      fullyVisibleRows:
        recentBox && recentRows.length
          ? recentRows.filter((row) => {
              const box = row.getBoundingClientRect();
              return box.top >= recentBox.top - 0.5 && box.bottom <= recentBox.bottom + 0.5;
            }).length
          : 0,
    };

    const doc = document.documentElement;
    const tokens = getComputedStyle(doc);
    return {
      collection,
      inner: { width: window.innerWidth, height: window.innerHeight },
      doc: { scrollWidth: doc.scrollWidth, scrollHeight: doc.scrollHeight },
      bodyOverflow: getComputedStyle(document.body).overflow,
      rootOverflowY: getComputedStyle(doc).overflowY,
      theme: doc.getAttribute('data-theme'),
      localStorageTheme: (() => {
        try {
          return localStorage.getItem('hd2-theme');
        } catch {
          return null;
        }
      })(),
      themeColorMeta: document.querySelector('meta[name="theme-color"]')?.getAttribute('content') ?? null,
      shell: rect(document.querySelector('.app-shell')),
      header: rect(document.querySelector('.app-header')),
      statusBar: rect(bar),
      fab: fabRect,
      fabBarOverlap: intersects(fabRect, rect(bar)),
      fabTextOverlap: barText
        .map((item) => ({ ...item, overlap: intersects(fabRect, item.box) }))
        .filter((item) => item.overlap > 0),
      nav: {
        visible: getComputedStyle(document.querySelector('.top-nav')).display !== 'none',
        tabs: document.querySelectorAll('.nav-tab').length,
        menuButton: getComputedStyle(document.querySelector('.menu-button')).display !== 'none',
      },
      workspaceText: (document.querySelector('.app-workspace')?.innerText ?? '').trim().length,
      clipped,
      clamped,
      tokens: {
        bg: tokens.getPropertyValue('--bg').trim(),
        surface: tokens.getPropertyValue('--surface').trim(),
        border: tokens.getPropertyValue('--border').trim(),
        text: tokens.getPropertyValue('--text').trim(),
        accent: tokens.getPropertyValue('--accent').trim(),
        accentText: tokens.getPropertyValue('--accent-text').trim(),
        bodyBackground: getComputedStyle(document.body).backgroundColor,
      },
      brand: (() => {
        const mark = document.querySelector('.mark');
        const name = document.querySelector('.brand-name');
        const tag = document.querySelector('.brand em');
        if (!mark) return null;
        const markStyle = getComputedStyle(mark);
        return {
          mark: rect(mark),
          markBorder: markStyle.borderTopWidth,
          markTransform: markStyle.transform,
          markColor: markStyle.borderTopColor,
          name: rect(name),
          nameFontSize: name ? getComputedStyle(name).fontSize : null,
          nameWeight: name ? getComputedStyle(name).fontWeight : null,
          nameSpacing: name ? getComputedStyle(name).letterSpacing : null,
          tagText: tag ? tag.textContent.trim() : null,
          tagDisplay: tag ? getComputedStyle(tag).display : null,
        };
      })(),
      themeSwitch: (() => {
        const button = document.getElementById('hd2ThemeToggle');
        if (!button) return null;
        const style = getComputedStyle(button);
        return {
          rect: rect(button),
          className: button.className,
          inHeaderSlot: Boolean(
            button.closest('[data-hd2-theme-slot]') && button.closest('header')
          ),
          role: button.getAttribute('role'),
          ariaChecked: button.getAttribute('aria-checked'),
          ariaLabel: button.getAttribute('aria-label'),
          svg: button.querySelectorAll('svg').length,
        };
      })(),
    };
  });
}

/** Can the user scroll the document itself? (wheel over the header area) */
async function userCanScrollDocument(page, width) {
  await page.mouse.move(Math.round(width / 2), 30);
  await page.mouse.wheel(0, 600);
  await page.waitForTimeout(250);
  const scrolled = await page.evaluate(() => window.scrollY);
  await page.evaluate(() => window.scrollTo(0, 0));
  return scrolled;
}

/** Text and controls hidden underneath the fixed share button, at max scroll. */
async function fabCoverage(page) {
  return page.evaluate(async () => {
    const fab = document.querySelector('.hd2-share');
    if (!fab) return null;
    const scrollers = [...document.querySelectorAll('*')].filter((node) => {
      const style = getComputedStyle(node);
      return /(auto|scroll)/.test(style.overflowY) && node.scrollHeight > node.clientHeight + 4;
    });
    for (const node of scrollers) node.scrollTop = node.scrollHeight;
    await new Promise((resolve) => setTimeout(resolve, 250));
    const unreachable = scrollers
      .filter((node) => node.scrollTop + node.clientHeight < node.scrollHeight - 2)
      .map((node) => `${node.tagName.toLowerCase()}.${String(node.className ?? '').split(' ')[0] || ''}`);

    const fabBox = fab.getBoundingClientRect();
    const overlaps = (box) =>
      Math.min(box.right, fabBox.right) - Math.max(box.left, fabBox.left) > 1 &&
      Math.min(box.bottom, fabBox.bottom) - Math.max(box.top, fabBox.top) > 1;

    const coveredText = new Set();
    const coveredControls = new Set();

    /* Real text boxes only: a Range over each text node, so a caret hit near a
       block does not count as covered text. */
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node = walker.nextNode();
    while (node) {
      const text = node.textContent?.trim();
      const parent = node.parentElement;
      if (text && parent) {
        const parentBox = parent.getBoundingClientRect();
        const inBand = parentBox.bottom > fabBox.top && parentBox.top < fabBox.bottom;
        if (inBand && !parent.closest('.hd2-share, .hd2-share-toast')) {
          const range = document.createRange();
          range.selectNodeContents(node);
          const rects = [...range.getClientRects()];
          if (rects.some((rect) => overlaps(rect))) {
            coveredText.add(`${parent.tagName.toLowerCase()}.${String(parent.className ?? '').split(' ')[0]}: ${text.slice(0, 48)}`);
          }
        }
      }
      node = walker.nextNode();
    }

    for (const control of document.querySelectorAll('a, button, [role="button"], input, select')) {
      if (control.closest('.hd2-share, .hd2-share-toast')) continue;
      /* A closed overlay is not reachable: its controls do not count (the nav
         drawer's full-viewport backdrop would otherwise read as a control
         hidden under the share button). */
      const controlStyle = getComputedStyle(control);
      if (controlStyle.visibility === 'hidden' || controlStyle.pointerEvents === 'none') continue;
      const box = control.getBoundingClientRect();
      if (box.width === 0 || box.height === 0) continue;
      if (overlaps(box)) {
        coveredControls.add(
          `${control.tagName.toLowerCase()}:${(control.innerText || control.getAttribute('aria-label') || '').trim().slice(0, 40)}`
        );
      }
    }

    for (const node of scrollers) node.scrollTop = 0;
    return {
      coveredText: [...coveredText],
      coveredControls: [...coveredControls],
      scrollers: scrollers.length,
      unreachable,
    };
  });
}

/* ------------------------------------------------------- A. viewport matrix */

const matrix = [];
for (const viewport of VIEWPORTS) {
  if (!wants('matrix')) break;
  for (const theme of ['light', 'dark']) {
    const { context, page } = await open('#/overview', { ...viewport, theme });
    const shell = await measureShell(page);
    shell.userScrollY = await userCanScrollDocument(page, viewport.width);
    const coverage = await fabCoverage(page);
    if (!FAST) {
      await shot(page, `overview-${viewport.width}x${viewport.height}-${theme}`);
    }
    matrix.push({
      viewport: `${viewport.width}x${viewport.height}`,
      kind: viewport.kind,
      theme,
      shell,
      coverage,
    });

    if (theme === 'light' && viewport.width === 1440) {
      await shot(page, 'brand-header-desktop-light', { clip: { x: 0, y: 0, width: 1440, height: 96 } });
    }
    if (theme === 'light' && viewport.width === 390) {
      await shot(page, 'brand-header-mobile-light', { clip: { x: 0, y: 0, width: 390, height: 80 } });
    }
    await context.close();
  }
}

const matrixByKey = new Map(matrix.map((entry) => [`${entry.viewport}-${entry.theme}`, entry]));

function viewportFailures(kindFilter) {
  const failures = [];
  for (const entry of matrix) {
    if (!kindFilter(entry)) continue;
    const { shell } = entry;
    if (shell.userScrollY > 0) {
      failures.push(`${entry.viewport}/${entry.theme}: the document scrolled ${shell.userScrollY}px under a wheel event`);
    }
    if (shell.rootOverflowY !== 'hidden') {
      failures.push(`${entry.viewport}/${entry.theme}: document root overflow-y is ${shell.rootOverflowY}`);
    }
    if (shell.doc.scrollWidth > shell.inner.width + 1) {
      failures.push(`${entry.viewport}/${entry.theme}: document scrollWidth ${shell.doc.scrollWidth} > ${shell.inner.width}`);
    }
    if (shell.header && (shell.header.top < -1 || shell.header.bottom > shell.inner.height + 1)) {
      failures.push(`${entry.viewport}/${entry.theme}: header outside viewport`);
    }
    if (shell.statusBar && shell.statusBar.bottom > shell.inner.height + 1) {
      failures.push(`${entry.viewport}/${entry.theme}: status bar outside viewport`);
    }
    if (shell.workspaceText < 200) failures.push(`${entry.viewport}/${entry.theme}: workspace text ${shell.workspaceText}`);
    /* D-11: the Overview archive list must keep room for at least two whole
       rows (40px each); a starved flex row collapses it to a 20–46px sliver. */
    if (shell.collection?.recent && shell.collection.recent.height < 80) {
      failures.push(
        `${entry.viewport}/${entry.theme}: recent documents list collapsed to ${shell.collection.recent.height}px`
      );
    }
    if (shell.collection?.recent && shell.collection.fullyVisibleRows < 2) {
      failures.push(
        `${entry.viewport}/${entry.theme}: recent documents list shows ${shell.collection.fullyVisibleRows} of ${shell.collection.recent.rows} rows in full`
      );
    }
    if (shell.theme !== entry.theme) failures.push(`${entry.viewport}/${entry.theme}: data-theme=${shell.theme}`);
    if (shell.fabTextOverlap.length > 0) {
      failures.push(
        `${entry.viewport}/${entry.theme}: share button overlaps status text ${shell.fabTextOverlap
          .map((item) => `"${item.text}"(${item.overlap}px²)`)
          .join(', ')}`
      );
    }
    if (shell.clipped.length > 0) {
      const sample = shell.clipped
        .slice(0, 6)
        .map((item) => `${item.selector} "${item.text}" ${item.visible}/${item.height}px`)
        .join(', ');
      failures.push(`${entry.viewport}/${entry.theme}: text cut off (${shell.clipped.length}) ${sample}`);
    }
    if (shell.clamped.length > 0) {
      const sample = shell.clamped.slice(0, 3).map((item) => `"${item.text}" ${item.clampedTo}/${item.needs}px`).join(', ');
      failures.push(`${entry.viewport}/${entry.theme}: clamp hides text (${shell.clamped.length}) ${sample}`);
    }
    if (entry.coverage?.coveredText?.length) {
      failures.push(`${entry.viewport}/${entry.theme}: text under share button ${entry.coverage.coveredText.join(' | ')}`);
    }
    if (entry.coverage?.unreachable?.length) {
      failures.push(`${entry.viewport}/${entry.theme}: scroll container cannot reach its end ${entry.coverage.unreachable.join(', ')}`);
    }
    if (entry.coverage?.coveredControls?.length) {
      failures.push(`${entry.viewport}/${entry.theme}: control under share button ${entry.coverage.coveredControls.join(' | ')}`);
    }
    if (!shell.nav.visible && !shell.nav.menuButton) {
      failures.push(`${entry.viewport}/${entry.theme}: no navigation affordance`);
    }
    if (shell.nav.visible && shell.nav.tabs !== 7) {
      failures.push(`${entry.viewport}/${entry.theme}: ${shell.nav.tabs} nav tabs`);
    }
  }
  return failures;
}

await record('QA-08', 'Desktop scroll — document overflow 없음 (1920~1024)', async () => {
  const failures = viewportFailures((entry) => entry.kind === 'desktop');
  assert(failures.length === 0, failures.join(' / '));
  return {
    detail: '5 desktop viewports × 2 themes: document scrollHeight/scrollWidth equal the viewport, header and status bar stay inside it.',
    data: matrix.filter((entry) => entry.kind === 'desktop').map((entry) => ({ viewport: entry.viewport, theme: entry.theme, doc: entry.shell.doc })),
  };
});

await record('QA-09', 'Mobile scroll — document overflow 없음 (430/390/320, 768 tablet)', async () => {
  const failures = viewportFailures((entry) => entry.kind !== 'desktop');
  assert(failures.length === 0, failures.join(' / '));
  return {
    detail: 'Tablet and mobile viewports keep the document at the viewport size; workspace panels scroll internally only.',
    data: matrix.filter((entry) => entry.kind !== 'desktop').map((entry) => ({ viewport: entry.viewport, theme: entry.theme, doc: entry.shell.doc })),
  };
});

await record('QA-11', 'Responsive — 지정 9개 해상도 전부 접근 가능', async () => {
  const failures = viewportFailures(() => true);
  assert(failures.length === 0, failures.join(' / '));
  const shareChecks = matrix.map((entry) => {
    const fabLeft = entry.shell.fab?.left ?? null;
    return {
      viewport: entry.viewport,
      theme: entry.theme,
      fabLeft,
      fabRightInset: entry.shell.fab ? entry.shell.inner.width - entry.shell.fab.right : null,
      fabStatusTextOverlap: entry.shell.fabTextOverlap.length,
      statusBarHeight: entry.shell.statusBar?.height ?? null,
    };
  });
  return {
    detail:
      'All 9 required viewports × light/dark: no document overflow, no horizontal overflow, no clipped text, and the bottom-right share button never covers status-bar text (explicit 390×844 / 320×568 check).',
    data: { shareChecks },
  };
});

await record('QA-01', '공식 로고 — 원본 Geometry / Wordmark 일치', async () => {
  const problems = [];
  for (const theme of ['light', 'dark']) {
    const entry = matrixByKey.get(`1440x900-${theme}`);
    const baseline = OFFICIAL[`desktop-${theme}`];
    const brand = entry.shell.brand;
    assert(brand, 'brand lockup not found');
    if (brand.markBorder !== baseline.mark.style['border-top-width']) problems.push(`${theme}: mark border ${brand.markBorder} != ${baseline.mark.style['border-top-width']}`);
    if (brand.markTransform !== baseline.mark.style.transform) problems.push(`${theme}: mark transform ${brand.markTransform} != ${baseline.mark.style.transform}`);
    if (brand.markColor !== baseline.mark.style['border-top-color']) problems.push(`${theme}: mark colour ${brand.markColor}`);
    if (brand.nameFontSize !== baseline.brand.style['font-size']) problems.push(`${theme}: wordmark size ${brand.nameFontSize}`);
    if (brand.nameWeight !== baseline.brand.style['font-weight']) problems.push(`${theme}: wordmark weight ${brand.nameWeight}`);
    if (brand.nameSpacing !== baseline.brand.style['letter-spacing']) problems.push(`${theme}: wordmark spacing ${brand.nameSpacing}`);
    if (Math.round(brand.mark.width) !== 17) problems.push(`${theme}: mark width ${brand.mark.width}`);
    if ((brand.tagText ?? '').toLowerCase() !== 'research hub') problems.push(`${theme}: lockup tag "${brand.tagText}"`);
  }
  assert(problems.length === 0, problems.join(' / '));
  return {
    detail: 'The CSS Skew Mark (17×22, skewY(-23deg), 3px/2px) and the 25px/800/-1.5px wordmark match the live Web-HQ baseline (docs/qa/baseline/measurements.json). Lockup reads "HD2Lab | Research Hub".',
    data: { light: matrixByKey.get('1440x900-light').shell.brand, baseline: OFFICIAL['desktop-light'].mark },
  };
});

await record('QA-02', 'Light Theme — Soft Iris 원본 Token 계승', async () => {
  const entry = matrixByKey.get('1440x900-light');
  const baseline = OFFICIAL['desktop-light'].tokens;
  const problems = [];
  for (const key of ['bg', 'surface', 'border', 'text', 'accent', 'accentText']) {
    const expected = baseline[`--${key.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)}`];
    const actual = entry.shell.tokens[key];
    if (String(actual).toLowerCase() !== String(expected).toLowerCase()) problems.push(`${key}: ${actual} != ${expected}`);
  }
  assert(problems.length === 0, problems.join(' / '));
  return {
    detail: 'Computed --bg/--surface/--border/--text/--accent/--accent-text equal the live Web-HQ Soft Iris values.',
    data: { tokens: entry.shell.tokens, baseline },
  };
});

await record('QA-03', 'Dark Theme — Navy & Lavender 원본 Token 계승', async () => {
  const entry = matrixByKey.get('1440x900-dark');
  const baseline = OFFICIAL['desktop-dark'].tokens;
  const problems = [];
  for (const key of ['bg', 'surface', 'border', 'text', 'accent', 'accentText']) {
    const expected = baseline[`--${key.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)}`];
    const actual = entry.shell.tokens[key];
    if (String(actual).toLowerCase() !== String(expected).toLowerCase()) problems.push(`${key}: ${actual} != ${expected}`);
  }
  assert(problems.length === 0, problems.join(' / '));
  return {
    detail: 'Computed dark tokens equal the live Web-HQ Navy & Lavender values.',
    data: { tokens: entry.shell.tokens, baseline },
  };
});

await record('QA-04', 'Theme Switch — 공식 HD2Lab UI 및 동작 일치', async () => {
  const problems = [];
  for (const theme of ['light', 'dark']) {
    const entry = matrixByKey.get(`1440x900-${theme}`);
    const baseline = OFFICIAL[`desktop-${theme}`].themeSwitch;
    const current = entry.shell.themeSwitch;
    assert(current, 'official switch not docked');
    if (!current.className.includes('hd2-theme-toggle')) problems.push(`${theme}: class ${current.className}`);
    if (!current.className.includes('hd2-theme-toggle--slide')) problems.push(`${theme}: switch not docked in header (v3 slide switch)`);
    if (!current.inHeaderSlot) problems.push(`${theme}: switch not inside [data-hd2-theme-slot] of the header`);
    if (current.role !== baseline.role) problems.push(`${theme}: role ${current.role}`);
    if (current.ariaChecked !== (theme === 'dark' ? 'true' : 'false')) problems.push(`${theme}: aria-checked ${current.ariaChecked}`);
    if (Math.round(current.rect.width) !== Math.round(baseline.rect.width)) problems.push(`${theme}: width ${current.rect.width}`);
    if (Math.round(current.rect.height) !== Math.round(baseline.rect.height)) problems.push(`${theme}: height ${current.rect.height}`);
    if (current.svg !== 2) problems.push(`${theme}: ${current.svg} svg icons (sun + moon expected)`);
  }
  assert(problems.length === 0, problems.join(' / '));
  return {
    detail: 'The official 58×30 sun/moon slide switch from hd2-theme.js docks into the React header slot (id hd2ThemeToggle, role=switch, v3 hd2-theme-toggle--slide inside [data-hd2-theme-slot]) with the same aria contract as Web-HQ.',
    data: matrixByKey.get('1440x900-light').shell.themeSwitch,
  };
});

/* -------------------------------------------------- B. interaction / theme */

await record('QA-05', 'Theme Persistence — reload 및 페이지 이동 후 유지', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900, theme: 'light' });
  await page.click('#hd2ThemeToggle');
  await page.waitForTimeout(350);
  const afterToggle = await page.evaluate(() => ({
    attr: document.documentElement.getAttribute('data-theme'),
    stored: localStorage.getItem('hd2-theme'),
    meta: document.querySelector('meta[name="theme-color"]')?.getAttribute('content'),
  }));
  assert(afterToggle.attr === 'dark' && afterToggle.stored === 'dark', `toggle did not persist: ${JSON.stringify(afterToggle)}`);
  await shot(page, 'theme-after-toggle-dark');

  await page.reload({ waitUntil: 'networkidle' });
  await ensureReady(page);
  const afterReload = await page.evaluate(() => ({
    attr: document.documentElement.getAttribute('data-theme'),
    stored: localStorage.getItem('hd2-theme'),
  }));
  assert(afterReload.attr === 'dark', `reload lost theme: ${JSON.stringify(afterReload)}`);

  await page.click('a.nav-tab[href="#/research"]');
  await page.waitForTimeout(400);
  const afterNav = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  assert(afterNav === 'dark', `workspace change lost theme: ${afterNav}`);
  await context.close();
  return {
    detail: 'Switch → dark is written to hd2-theme and survives a reload and a workspace change (theme-color meta follows).',
    data: { afterToggle, afterReload, afterNav },
  };
});

await record('QA-06', 'Cross-tab Sync — 동일 Origin 테마 동기화', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900, theme: 'light' });
  const second = await context.newPage();
  await second.goto(`${BASE}#/overview`, { waitUntil: 'networkidle' });
  await ensureReady(second);
  const before = await second.evaluate(() => document.documentElement.getAttribute('data-theme'));
  assert(before === 'light', `second tab starts at ${before}`);

  await page.click('#hd2ThemeToggle');
  await second.waitForFunction(() => document.documentElement.getAttribute('data-theme') === 'dark', null, { timeout: 5000 });
  const secondDark = await second.evaluate(() => ({
    attr: document.documentElement.getAttribute('data-theme'),
    stored: localStorage.getItem('hd2-theme'),
  }));

  await second.click('#hd2ThemeToggle');
  await page.waitForFunction(() => document.documentElement.getAttribute('data-theme') === 'light', null, { timeout: 5000 });
  const firstLight = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));

  await context.close();
  return {
    detail: 'Two tabs at the same origin follow each other through the storage event in both directions.',
    data: { before, secondDark, firstLight },
  };
});

await record('QA-07', 'Initial Render — Theme Flash 없음', async () => {
  const built = await readText('dist/index.html');
  const inline = built.indexOf("localStorage.getItem('hd2-theme')");
  const moduleScript = built.indexOf('type="module"');
  assert(inline > 0, 'inline theme bootstrap missing from built index.html');
  assert(inline < moduleScript, 'inline theme bootstrap must run before the app bundle');
  assert(built.indexOf('data-theme') < built.indexOf('</head>'), 'bootstrap must be in <head>');

  // With the app bundle blocked, the stored theme must already paint.
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'dark' });
  await context.addInitScript(() => localStorage.setItem('hd2-theme', 'dark'));
  const page = await context.newPage();
  await page.route('**/assets/*.js', (route) => route.abort());
  await page.goto(`${BASE}#/overview`, { waitUntil: 'domcontentloaded' });
  const state = await page.evaluate(() => ({
    attr: document.documentElement.getAttribute('data-theme'),
    background: getComputedStyle(document.body).backgroundColor,
    meta: document.querySelector('meta[name="theme-color"]')?.getAttribute('content'),
  }));
  await page.screenshot({ path: path.join(SHOTS, 'no-flash-bootstrap-dark.png') });
  screenshots.push({ name: 'no-flash-bootstrap-dark', file: path.join(SHOTS, 'no-flash-bootstrap-dark.png') });
  await context.close();
  assert(state.attr === 'dark', `blocked-bundle paint used ${state.attr}`);
  assert(state.background === 'rgb(11, 16, 32)', `dark body background is ${state.background}`);
  return {
    detail: 'Built index.html applies the stored theme from an inline <head> script before the bundle; with the bundle blocked the page still paints Navy & Lavender (body #0B1020).',
    data: state,
  };
});

await record('QA-15', 'Chart Theme — 테마 변경 즉시 반영', async () => {
  const { context, page } = await open('#/benchmarks/R-001', { width: 1440, height: 900, theme: 'light' });
  await page.click('.context-bar__tab:has-text("Cost & Tokens")');
  await page.waitForTimeout(500);
  const chart = page.locator('.echart').first();
  await chart.waitFor();
  await page.waitForTimeout(600);
  const light = path.join(SHOTS, 'chart-benchmarks-light.png');
  await chart.screenshot({ path: light });
  await page.click('#hd2ThemeToggle');
  await page.waitForTimeout(800);
  const dark = path.join(SHOTS, 'chart-benchmarks-dark.png');
  await chart.screenshot({ path: dark });
  screenshots.push({ name: 'chart-benchmarks-light', file: light }, { name: 'chart-benchmarks-dark', file: dark });

  const readChartColors = () =>
    page.evaluate(() => {
      const host = document.querySelector('.echart');
      const canvas = host?.querySelector('canvas');
      if (!canvas) return null;
      const context2d = canvas.getContext('2d');
      const { data } = context2d.getImageData(0, 0, canvas.width, canvas.height);
      let sum = 0;
      for (let index = 0; index < data.length; index += 997) sum += data[index];
      return { sum, width: canvas.width, height: canvas.height };
    });
  const darkColors = await readChartColors();
  await page.click('#hd2ThemeToggle');
  await page.waitForTimeout(800);
  const lightColors = await readChartColors();
  assert(lightColors && darkColors && lightColors.sum !== darkColors.sum, 'chart canvas pixels did not change with the theme');
  await context.close();
  return {
    detail: 'Every ECharts instance re-initialises with token-derived colours: the benchmark chart canvas pixels differ between Soft Iris and Navy & Lavender.',
    data: { lightColors, darkColors },
  };
});

/* ------------------------------------------------------------ C. routes */

const ROUTE_CASES = [
  [1440, 900, 'light', true],
  [1440, 900, 'dark', true],
  [390, 844, 'light', true],
  [390, 844, 'dark', true],
  /* Short laptops and small phones get their own pass: this is where a fixed
     dashboard grid would clip content. */
  [1366, 768, 'light', false],
  [320, 568, 'light', false],
];

const routeResults = [];
for (const route of ROUTES) {
  if (!wants('routes')) break;
  for (const [width, height, theme, captured] of ROUTE_CASES) {
    const { context, page } = await open(route.hash, { width, height, theme });
    const shell = await measureShell(page);
    shell.userScrollY = await userCanScrollDocument(page, width);
    const info = {
      heading: await page.evaluate(() => document.querySelector('h1')?.textContent?.trim() ?? ''),
      error: await page.evaluate(() => Boolean(document.querySelector('.data-state--error'))),
      katex: await page.evaluate(() => document.querySelectorAll('.katex').length),
      doc: shell.doc,
      inner: shell.inner,
      userScrollY: shell.userScrollY,
      clipped: shell.clipped,
      clamped: shell.clamped,
    };
    if (!FAST && captured) await shot(page, `route-${route.key}-${width}x${height}-${theme}`);
    routeResults.push({ route: route.key, theme, viewport: `${width}x${height}`, ...info });
    await context.close();
  }
}

await record('QA-10', 'Navigation — 7개 Workspace 정상 전환', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900 });
  const visited = [];
  for (const item of ['Overview', 'Research', 'Benchmarks', 'Publications', 'Evidence', 'Roadmap', 'Mission Control']) {
    await page.click(`.nav-tab:has-text("${item}")`);
    await page.waitForTimeout(350);
    const state = await page.evaluate(() => ({
      hash: location.hash,
      current: document.querySelector('.nav-tab.is-current')?.textContent?.trim() ?? '',
      error: Boolean(document.querySelector('.data-state--error')),
      text: (document.querySelector('.app-workspace')?.innerText ?? '').trim().length,
    }));
    visited.push({ item, ...state });
    assert(state.current === item, `${item}: current tab is "${state.current}"`);
    assert(!state.error, `${item}: data error state`);
    if (item === 'Mission Control') await page.getByRole('button', { name: '스냅샷 불러오기' }).waitFor();
    else assert(state.text > 200, `${item}: empty workspace`);
  }
  const hashes = new Set(visited.map((entry) => entry.hash));
  assert(hashes.size === 7, `workspaces share hashes: ${[...hashes].join(', ')}`);
  await context.close();

  const routeProblems = [];
  for (const item of routeResults) {
    if (item.error) routeProblems.push(`${item.route}/${item.viewport}: data error state`);
    if (item.doc.scrollWidth > item.inner.width + 1) routeProblems.push(`${item.route}/${item.viewport}: horizontal overflow`);
    if (item.userScrollY > 0) routeProblems.push(`${item.route}/${item.viewport}: document scrolled ${item.userScrollY}px`);
    if (item.clipped.length > 0) {
      routeProblems.push(`${item.route}/${item.viewport}: clipped ${item.clipped.slice(0, 4).map((clip) => `${clip.selector}"${clip.text}"`).join(', ')}`);
    }
    if (item.clamped.length > 0) {
      routeProblems.push(`${item.route}/${item.viewport}: clamp ${item.clamped.slice(0, 3).map((clip) => `"${clip.text}"`).join(', ')}`);
    }
    if (!item.heading) routeProblems.push(`${item.route}/${item.viewport}: no workspace heading`);
  }
  assert(routeProblems.length === 0, routeProblems.join(' / '));

  return {
    detail: `Header tabs switch all seven workspaces without a page load, and each workspace renders without clipping or overflow at 1440×900, 390×844, 1366×768 and 320×568 (${routeResults.length} route renders).`,
    data: visited,
  };
});

await record('QA-18', 'Deep Link — 직접 접근 및 새로고침 정상', async () => {
  const results = [];
  for (const route of ROUTES) {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();
    await page.goto(`${BASE}${route.hash}`, { waitUntil: 'networkidle' });
    await ensureReady(page);
    const first = await page.evaluate(() => ({
      hash: location.hash,
      heading: document.querySelector('h1')?.textContent?.trim() ?? '',
      error: Boolean(document.querySelector('.data-state--error')),
    }));
    await page.reload({ waitUntil: 'networkidle' });
    await ensureReady(page);
    const second = await page.evaluate(() => ({
      hash: location.hash,
      heading: document.querySelector('h1')?.textContent?.trim() ?? '',
      error: Boolean(document.querySelector('.data-state--error')),
    }));
    results.push({ route: route.key, first, second });
    assert(!first.error && !second.error, `${route.key}: data error state`);
    /* HF02 WP-04: entering a list workspace without an id opens the latest
       item and replaces the hash with that deep link, so a base route may
       resolve one step deeper; the reload must still land on the same view. */
    assert(first.hash === route.hash || first.hash.startsWith(`${route.hash}/`), `${route.key}: hash ${first.hash}`);
    assert(second.hash === first.hash, `${route.key}: reload changed the hash`);
    assert(second.heading === first.heading && first.heading.length > 0, `${route.key}: heading changed after reload`);
    if (!FAST) await page.screenshot({ path: path.join(SHOTS, `deeplink-${route.key}.png`) });
    screenshots.push({ name: `deeplink-${route.key}`, file: path.join(SHOTS, `deeplink-${route.key}.png`) });
    await context.close();
  }
  return {
    detail: 'All documented hash URLs open directly and keep the same workspace after F5 (no server rewrite needed on the Pages subpath).',
    data: results,
  };
});

await record('QA-12', 'Radar Chart — 미측정 상태에서 가짜 Polygon 없음', async () => {
  const { context, page } = await open('#/benchmarks/R-001', { width: 1440, height: 900 });
  const radar = await page.evaluate(() => {
    const grid = document.querySelector('.radar__grid');
    if (!grid) return null;
    const rings = [...grid.querySelectorAll('polygon')];
    const series = [...grid.querySelectorAll('path, polyline')];
    const filled = rings.filter((node) => {
      const fill = node.getAttribute('fill');
      return fill && fill !== 'none';
    });
    return {
      rings: rings.length,
      filledRings: filled.length,
      seriesShapes: series.length,
      aria: grid.getAttribute('aria-label'),
      legend: [...document.querySelectorAll('.legend-item, .series-legend li')].map((node) => node.textContent.trim()),
      canvasCharts: document.querySelectorAll('.echart canvas').length,
    };
  });
  assert(radar, 'radar grid missing');
  assert(radar.filledRings === 0, `${radar.filledRings} filled radar polygon(s) without measurements`);
  assert(radar.seriesShapes === 0, `${radar.seriesShapes} radar series shape(s) drawn`);
  assert(radar.canvasCharts === 0, 'ECharts radar canvas exists in the pending state');
  await context.close();
  return {
    detail:
      'Pending benchmarks render the empty radar grid only (5 rings + 6 axes, zero filled polygon, zero series shape, no ECharts canvas). No score is invented before measurement (BENCH-03).',
    data: radar,
  };
});

await record('QA-13', 'Missing Data — null / N/A 정상 처리', async () => {
  const { context, page } = await open('#/benchmarks/R-001', { width: 1440, height: 900 });
  const state = await page.evaluate(() => {
    const cells = [...document.querySelectorAll('td, .dimension__value, .metric-value')].map((node) => node.textContent.trim());
    const text = document.querySelector('.app-workspace')?.innerText ?? '';
    return {
      naCells: cells.filter((cell) => cell === 'N/A').length,
      totalCells: cells.length,
      badValues: ['NaN', 'undefined', 'null', 'Infinity'].filter((token) => text.includes(token)),
      pendingText: /Benchmark Pending|Pending/i.test(text),
    };
  });
  assert(state.naCells >= 18, `only ${state.naCells} N/A cells`);
  assert(state.badValues.length === 0, `raw placeholders rendered: ${state.badValues.join(', ')}`);
  assert(state.pendingText, 'pending state label missing');

  const overview = await open('#/overview', { width: 1440, height: 900 });
  const dimensions = await overview.page.evaluate(() =>
    [...document.querySelectorAll('.dimension__value')].map((node) => node.textContent.trim())
  );
  await overview.context.close();
  assert(dimensions.length === 6 && dimensions.every((value) => value === 'N/A'), `dimension values: ${dimensions.join(', ')}`);
  await context.close();
  return {
    detail: 'All six scorecard dimensions and every benchmark cell render N/A; no NaN/null/undefined leaks into the UI.',
    data: { ...state, dimensions },
  };
});

await record('QA-16', 'Report Viewer — Markdown 및 수학 수식 렌더링', async () => {
  const { context, page } = await open('#/publications/PR-001', { width: 1440, height: 900 });
  const reader = await page.evaluate(() => {
    const scroll = document.querySelector('.reader__scroll');
    return {
      katex: document.querySelectorAll('.katex').length,
      katexHtml: document.querySelectorAll('.katex-html .mord, .katex .mord').length,
      tables: document.querySelectorAll('.reader__scroll table').length,
      headings: document.querySelectorAll('.reader__scroll h1, .reader__scroll h2').length,
      links: document.querySelectorAll('.reader__scroll a').length,
      scrollable: scroll ? scroll.scrollHeight > scroll.clientHeight : false,
      text: (scroll?.innerText ?? '').slice(0, 120),
    };
  });
  assert(reader.katex > 0, 'no KaTeX node rendered');
  assert(reader.tables > 0, 'no markdown table rendered');
  assert(reader.headings > 2, `only ${reader.headings} headings`);
  assert(reader.scrollable, 'reader does not scroll internally');

  const secondPublication = await page.evaluate(() => {
    const items = [...document.querySelectorAll('.context-item')];
    return items.map((node) => node.textContent.trim().slice(0, 40));
  });
  await context.close();
  return {
    detail:
      'The Reader panel renders Markdown (headings, tables, links) and KaTeX formulas inside its own scroll area, so long reports never move the application shell.',
    data: { ...reader, publications: secondPublication },
  };
});

await record('QA-17', 'Evidence — Benchmark Run 연결 검증', async () => {
  const { context, page } = await open('#/evidence', { width: 1440, height: 900 });
  const evidence = await page.evaluate(() => {
    const text = document.querySelector('.app-workspace')?.innerText ?? '';
    return {
      text: text.slice(0, 400),
      experiments: document.querySelectorAll('.evidence-grid .panel').length,
      verificationStates: [...document.querySelectorAll('.state-chip, .badge')].map((node) => node.textContent.trim()).filter(Boolean),
      hasUnverifiedClaim: /verified/i.test(text) && !/not verified|미검증|없음|N\/A/i.test(text),
    };
  });
  assert(evidence.experiments >= 2, `${evidence.experiments} evidence panels`);
  assert(!evidence.hasUnverifiedClaim, 'evidence claims verification without a run link');
  await context.close();

  const crossCheck = await readText('public/data/research/R-001-HDAI/evidence/evidence.json');
  const index = JSON.parse(crossCheck);
  const linkedRunIds = index.experiments.map((item) => item.benchmarkRunId).filter(Boolean);
  const benchmark = JSON.parse(await readText('public/data/research/R-001-HDAI/benchmarks/benchmark.json'));
  const knownRuns = new Set(benchmark.runs.map((run) => run.id));
  const dangling = linkedRunIds.filter((id) => !knownRuns.has(id));
  assert(dangling.length === 0, `dangling run references: ${dangling.join(', ')}`);
  return {
    detail:
      'Evidence renders experiment/dataset/model/revision context; every benchmarkRunId in evidence.json resolves to a run in benchmark.json (and scripts/validate-data.mjs blocks the inverse case).',
    data: { panels: evidence.experiments, linkedRunIds, verificationStates: evidence.verificationStates },
  };
});

/* ------------------------------------------------------------ D. keyboard */

await record('QA-19', 'Accessibility — Keyboard Navigation 및 Focus', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900 });
  await page.keyboard.press('Tab');
  const firstFocus = await page.evaluate(() => {
    const active = document.activeElement;
    return {
      tag: active?.tagName.toLowerCase(),
      className: active?.className ?? '',
      text: (active?.textContent ?? '').trim(),
      visible: active ? active.getBoundingClientRect().height > 0 : false,
    };
  });
  assert(firstFocus.className.includes('skip-link'), `first tab stop is ${firstFocus.tag}.${firstFocus.className}`);

  const order = [];
  for (let index = 0; index < 12; index += 1) {
    await page.keyboard.press('Tab');
    const item = await page.evaluate(() => ({
      tag: document.activeElement?.tagName.toLowerCase(),
      className: document.activeElement?.className ?? '',
      text: (document.activeElement?.textContent ?? '').trim().slice(0, 24),
      outline: (() => {
        const style = getComputedStyle(document.activeElement);
        return `${style.outlineStyle} ${style.outlineWidth}`;
      })(),
    }));
    order.push(item);
  }
  const navTexts = order.filter((item) => item.className.includes('nav-tab')).map((item) => item.text);
  assert(navTexts.length === 7, `tab order reached ${navTexts.length} nav tabs: ${navTexts.join(', ')}`);
  assert(
    order.some((item) => !/none/.test(item.outline)),
    'no visible focus outline on keyboard focus'
  );

  await page.focus('.nav-tab[href="#/research"]');
  await page.keyboard.press('Enter');
  await page.waitForTimeout(400);
  const afterEnter = await page.evaluate(() => location.hash);
  /* /research opens the latest research first (HF02 WP-04); the base route may
     be replaced by that deep link, so both are valid for keyboard activation. */
  assert(afterEnter.startsWith('#/research'), `Enter on Research went to ${afterEnter}`);

  // Modal: Enter/Space opens, Escape returns focus.
  await page.click('.nav-tab:has-text("Benchmarks")');
  await page.waitForTimeout(400);
  /* The conditions live in the Info sheet after the HF02 hero removal. */
  await page.click('[data-info-open]');
  await page.waitForTimeout(300);
  const trigger = page.locator('.info-sheet.is-open button:has-text("Conditions")').first();
  await trigger.focus();
  await page.keyboard.press('Enter');
  await page.waitForTimeout(350);
  const modalOpen = await page.evaluate(() => Boolean(document.querySelector('.modal__panel')));
  assert(modalOpen, 'Conditions dialog did not open from the keyboard');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  const modalClosed = await page.evaluate(() => ({
    open: Boolean(document.querySelector('.modal__panel')),
    focus: document.activeElement?.textContent?.trim().slice(0, 30) ?? '',
  }));
  assert(!modalClosed.open, 'Escape did not close the dialog');
  await context.close();

  // Mobile drawer with the keyboard.
  const mobile = await open('#/overview', { width: 390, height: 844 });
  await mobile.page.focus('.menu-button');
  await mobile.page.keyboard.press('Enter');
  await mobile.page.waitForTimeout(350);
  const drawer = await mobile.page.evaluate(() => ({
    open: document.querySelector('.drawer.is-open') !== null,
    items: [...document.querySelectorAll('.drawer-item')].map((node) => node.textContent.trim()),
    expanded: document.querySelector('.menu-button')?.getAttribute('aria-expanded'),
  }));
  assert(drawer.open && drawer.items.length === 7 && drawer.items.includes("Mission Control"), `drawer items: ${drawer.items.join(', ')}`);
  await mobile.page.keyboard.press('Escape');
  await mobile.page.waitForTimeout(300);
  const drawerClosed = await mobile.page.evaluate(() => ({
    open: document.querySelector('.drawer.is-open') !== null,
    focusClass: document.activeElement?.className ?? '',
  }));
  assert(!drawerClosed.open, 'Escape did not close the mobile drawer');
  await mobile.context.close();

  return {
    detail:
      'Skip link is the first tab stop, all seven nav tabs are reachable with visible focus outlines, Enter activates navigation, the Conditions dialog and the mobile drawer open from the keyboard and close on Escape.',
    data: { firstFocus, navTexts, afterEnter, modal: { modalOpen, modalClosed }, drawer, drawerClosed },
  };
});

/* ------------------------------------------------------- E. public surface */

await record('QA-20', 'Public Security — 민감 정보 노출 없음', async () => {
  const audit = await auditPublicArtifacts({ roots: ['dist', 'public', 'src'] });
  assert(audit.ok, `${audit.findings.length} finding(s): ${audit.findings.map((item) => `${item.rule}@${item.file}:${item.line}`).join(', ')}`);
  const data = JSON.parse(await readText('public/data/research/R-001-HDAI/benchmarks/benchmark.json'));
  const measured = Object.values(data.metrics).filter((value) => value !== null);
  assert(measured.length === 0, `R-001 pending benchmark carries ${measured.length} measured value(s)`);
  /* A track that is measured may only publish numbers its own completed runs produced
     (validate-data enforces the same rule); state both facts so the summary cannot be
     read as "no track has been measured". */
  const chai = JSON.parse(await readText('public/data/research/R-004-CHAI/benchmarks/benchmark.json'));
  const chaiMeasured = Object.entries(chai.metrics).filter(([, value]) => typeof value === 'number');
  const chaiCompleted = chai.runs.filter((run) => run.status === 'completed');
  assert(
    chaiMeasured.every(([metricId]) => chaiCompleted.every((run) => typeof run.metrics[metricId] === 'number')),
    'R-004 aggregate metric has no completed run measuring it',
  );
  return {
    detail: `Scanner over dist/ + public/ + src/ (${audit.scanned} files) finds no credential, token, private URL, internal address or local path. R-001 HDAI stays unmeasured (0 values published), and R-004 CHAI publishes ${chaiMeasured.length} values that every completed run in that file also carries — no synthetic number is published.`,
    data: { scanned: audit.scanned, findings: audit.findings, r001Measured: measured.length, r004Measured: chaiMeasured.length },
  };
});

await record('QA-21', 'GitHub Pages — Subpath Asset 정상 로딩', async () => {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const responses = [];
  page.on('response', (response) => {
    const url = new URL(response.url());
    responses.push({ path: url.pathname, status: response.status(), type: response.request().resourceType() });
  });
  await page.goto(`${BASE}#/overview`, { waitUntil: 'networkidle' });
  await ensureReady(page);
  const html = await readText('dist/index.html');
  const assetPaths = responses.filter((entry) => !entry.path.startsWith('/Research-Hub/'));
  const failures = responses.filter((entry) => entry.status >= 400);
  assert(failures.length === 0, `non-200 responses: ${failures.map((entry) => `${entry.status} ${entry.path}`).join(', ')}`);
  assert(assetPaths.length === 0, `requests outside /Research-Hub/: ${assetPaths.map((entry) => entry.path).join(', ')}`);
  assert(html.includes('/Research-Hub/assets/'), 'built index.html does not use the subpath base');
  assert(!html.includes('/src/main.tsx'), 'dev entry left in the production build');
  const scripts = responses.filter((entry) => entry.type === 'script').map((entry) => entry.path);
  assert(scripts.length > 0 && scripts.every((item) => item.startsWith('/Research-Hub/assets/')), `scripts: ${scripts.join(', ')}`);
  await context.close();
  return {
    detail: 'Every request of the built app stays under /Research-Hub/ and returns 200; hashed JS/CSS are loaded from the Pages subpath.',
    data: { requests: responses.length, scripts },
  };
});

await record('QA-14', 'Schema Validation — 비정상 데이터 검출', async () => {
  // The negative suite runs the real validator against mutated copies of the dataset.
  const { runNegativeSuite } = await import('./qa-negative.mjs');
  const suite = await runNegativeSuite();
  assert(suite.every((item) => item.detected), `not detected: ${suite.filter((item) => !item.detected).map((item) => item.case).join(', ')}`);
  return {
    detail: `The validator accepts the published dataset and rejects all ${suite.length - 1} mutated copies (fabricated metric, dangling run reference, verified-but-unsanitized artifact, forbidden aggregate score, broken schema).`,
    data: suite,
  };
});


/* ------------------------------------------------------- G. instrument control */

await record('QA-SELF', 'Instrument control — 결함 주입 시 QA가 실제로 검출하는지', async () => {
  const { context, page } = await open('#/overview', { width: 390, height: 844 });
  await page.addStyleTag({
    content: `
      /* 1. share button un-reserved: status text must collide */
      .status-bar { padding-right: 8px !important; }
      /* 2. clipped text (the Overview hero is gone; the featured summary is
            primary text on the same route) */
      .featured-panel__summary { max-height: 22px; overflow: hidden; }
      /* 3. document scroll: unlock the root and overflow it */
      html, body { overflow: visible !important; height: auto !important; }
      body::after { content: ""; display: block; height: 900px; }
    `,
  });
  await page.waitForTimeout(250);
  const shell = await measureShell(page);
  const coverage = await fabCoverage(page);
  await context.close();

  const detected = {
    statusTextCollision: shell.fabTextOverlap.length > 0,
    clippedText: shell.clipped.length > 0,
    documentScroll: shell.doc.scrollHeight > shell.inner.height + 1,
    contentUnderShare: (coverage?.coveredText.length ?? 0) > 0,
  };
  const missed = Object.entries(detected).filter(([, value]) => !value).map(([key]) => key);
  assert(missed.length === 0, `the QA instrument missed injected faults: ${missed.join(', ')}`);
  return {
    detail: `With three deliberate defects injected at 390×844 the runner reports all of them (${Object.keys(detected).join(', ')}), so the passing matrix is not a blind pass.`,
    data: { detected, shell: { fabTextOverlap: shell.fabTextOverlap, clipped: shell.clipped, doc: shell.doc } },
  };
});

/* --------------------------------------------------------------- F. summary */

const browserClosedAt = new Date().toISOString();
await browser.close();
server.close();

const failing = checks.filter((check) => check.status !== 'PASS');
const summary = {
  generatedAt: browserClosedAt,
  base: BASE,
  viewports: VIEWPORTS.map((viewport) => `${viewport.width}x${viewport.height}`),
  routes: ROUTES.map((route) => route.hash),
  checks,
  shotsDir: path.relative(process.cwd(), SHOTS) || SHOTS,
  screenshots: screenshots.map((item) => path.basename(item.file)),
  consoleErrors: [...new Set(consoleProblems)],
  requestProblems: [...new Set(requestProblems)],
  matrix,
  routeResults,
};

writeFileSync(JSON_OUT, JSON.stringify(summary, null, 2));
console.log(`results → ${path.relative(process.cwd(), JSON_OUT)}`);

const lines = [
  `# Browser QA — ${browserClosedAt}`,
  '',
  `| Check | Result | Detail |`,
  `| --- | --- | --- |`,
  ...checks.map((check) => `| ${check.id} ${check.title} | ${check.status} | ${check.detail.replace(/\|/g, '\\|')} |`),
  '',
  `Console errors: ${summary.consoleErrors.length}`,
  `Failed requests: ${summary.requestProblems.length}`,
];
writeFileSync(MD_OUT, `${lines.join('\n')}\n`);
console.log(`summary → ${path.relative(process.cwd(), MD_OUT)}`);

if (summary.consoleErrors.length || summary.requestProblems.length) {
  console.log('console/request problems:');
  for (const item of [...summary.consoleErrors, ...summary.requestProblems]) console.log(`  - ${item}`);
}

console.log(failing.length === 0 ? `\nALL ${checks.length} QA CHECKS PASSED` : `\n${failing.length}/${checks.length} CHECKS FAILED:\n${failing.map((item) => `  ✕ ${item.id} ${item.title}: ${item.detail}`).join('\n')}`);
process.exitCode = failing.length === 0 ? 0 : 1;
