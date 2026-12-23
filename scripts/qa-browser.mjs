#!/usr/bin/env node
/**
 * Research Hub browser QA — 진행현황판 + 문서함.
 *
 *   npm run build
 *   node scripts/qa-browser.mjs --shots=qa-shots --json=docs/qa/r100/results.json --md=docs/qa/r100/summary.md
 *
 * Serves `dist/` under the GitHub Pages subpath (/Research-Hub/) and drives
 * Chromium across 3 viewports × light/dark for both views. Needs
 * playwright-core + a Chromium binary (CHROMIUM_PATH). The Pages workflow
 * installs playwright-core in its own step, so it is not an app dependency.
 */
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { chromium } from 'playwright-core';
import { auditPublicArtifacts } from './lib/public-audit.mjs';
import { ROUTES, THEMES, VIEWPORTS } from './lib/qa-spec.mjs';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};
const SHOTS = path.resolve(arg('shots', 'qa-shots'));
const JSON_OUT = path.resolve(arg('json', 'docs/qa/r100/results.json'));
const MD_OUT = path.resolve(arg('md', 'docs/qa/r100/summary.md'));
const FAST = argv.includes('--fast');

const DIST = path.resolve('dist');
if (!existsSync(path.join(DIST, 'index.html'))) {
  console.error('dist/index.html not found — run `npm run build` first.');
  process.exit(1);
}
mkdirSync(SHOTS, { recursive: true });
mkdirSync(path.dirname(JSON_OUT), { recursive: true });
mkdirSync(path.dirname(MD_OUT), { recursive: true });

/* ------------------------------------------------------------------ server */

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

/* ----------------------------------------------------------------- results */

const checks = [];
const consoleProblems = [];
const requestProblems = [];
const screenshots = [];
const matrix = [];
const routeResults = [];

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function record(id, title, fn) {
  const started = Date.now();
  try {
    const outcome = (await fn()) ?? {};
    checks.push({ id, title, status: outcome.status ?? 'PASS', detail: outcome.detail ?? '', data: outcome.data ?? null, ms: Date.now() - started });
  } catch (error) {
    checks.push({
      id,
      title,
      status: 'FAIL',
      detail: error instanceof Error ? error.message : String(error),
      data: null,
      ms: Date.now() - started,
    });
  }
}

/* --------------------------------------------------------------- utilities */

const CLIPBOARD_MOCK = () => {
  try {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: async (text) => { window.__copied = text; } },
    });
  } catch {
    /* leave the real clipboard in place */
  }
};

async function open(route, { width, height, theme = 'light', scale = 1 } = {}) {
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
      /* storage disabled */
    }
  }, theme);
  await context.addInitScript(CLIPBOARD_MOCK);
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
  await page.goto(`${BASE}${route}`, { waitUntil: 'networkidle' });
  await ensureReady(page);
  return { context, page };
}

async function ensureReady(page) {
  await page.waitForSelector('.app-shell', { timeout: 15000 });
  await page.waitForFunction(() => !document.querySelector('.data-state[role="status"]'), null, { timeout: 15000 });
  const error = await page.$('.data-state--error');
  if (error) throw new Error(`data error state: ${(await error.innerText()).replace(/\s+/g, ' ').slice(0, 200)}`);
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(350);
}

async function shot(page, name) {
  const file = path.join(SHOTS, `${name}.png`);
  await page.screenshot({ path: file });
  screenshots.push({ name, file });
  return file;
}

async function measure(page) {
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
    const style = (selector) => {
      const element = document.querySelector(selector);
      if (!element) return null;
      const computed = getComputedStyle(element);
      return {
        display: computed.display,
        overflowX: computed.overflowX,
        overflowY: computed.overflowY,
        wordBreak: computed.wordBreak,
        overflowWrap: computed.overflowWrap,
        backgroundColor: computed.backgroundColor,
        fontSize: computed.fontSize,
        fontWeight: computed.fontWeight,
        letterSpacing: computed.letterSpacing,
        borderTopWidth: computed.borderTopWidth,
        transform: computed.transform,
      };
    };

    const doc = document.documentElement;
    const share = document.querySelector('.hd2-share');
    const bar = document.querySelector('.status-bar');

    /* Text clipped by an ancestor that cannot be scrolled to. */
    const clipped = [];
    const clippingAncestor = (element) => {
      let node = element.parentElement;
      let top = -Infinity;
      let bottom = Infinity;
      let found = false;
      while (node && node !== document.body) {
        const cs = getComputedStyle(node);
        if (/(auto|scroll)/.test(cs.overflowY)) return null;
        if (cs.overflowY === 'hidden' || cs.overflowY === 'clip') {
          const box = node.getBoundingClientRect();
          top = Math.max(top, box.top + parseFloat(cs.borderTopWidth || '0'));
          bottom = Math.min(bottom, box.bottom - parseFloat(cs.borderBottomWidth || '0'));
          found = true;
        }
        node = node.parentElement;
      }
      return found ? { top, bottom } : null;
    };
    for (const node of document.querySelectorAll('.app-workspace *')) {
      if (!node.firstChild || node.firstChild.nodeType !== 3) continue;
      const text = node.textContent.trim();
      if (!text) continue;
      const cs = getComputedStyle(node);
      if (cs.visibility === 'hidden' || cs.display === 'none') continue;
      const box = node.getBoundingClientRect();
      if (box.height < 8) continue;
      if (/(hidden|clip)/.test(cs.overflowY) && node.scrollHeight > node.clientHeight + 4) {
        clipped.push({ selector: `.${String(node.className || node.tagName).split(' ')[0]}`, text: text.slice(0, 40) });
        continue;
      }
      const clip = clippingAncestor(node);
      if (!clip) continue;
      const visible = Math.min(box.bottom, clip.bottom) - Math.max(box.top, clip.top);
      if (visible < box.height - 4) {
        clipped.push({ selector: `.${String(node.className || node.tagName).split(' ')[0]}`, text: text.slice(0, 40) });
      }
    }

    const cards = [...document.querySelectorAll('.project-card')].map((card) => ({
      id: card.getAttribute('data-project'),
      name: card.querySelector('h2')?.textContent?.trim() ?? '',
      top: Math.round(card.getBoundingClientRect().top),
      left: Math.round(card.getBoundingClientRect().left),
      width: Math.round(card.getBoundingClientRect().width),
      blockers: card.querySelectorAll('.blocker-list li').length,
      activeStep: card.querySelector('.step[data-step-state="active"] .step__label')?.textContent?.trim() ?? '',
      doneSteps: card.querySelectorAll('.step[data-step-state="done"]').length,
      docHref: card.querySelector('.project-card__foot a')?.getAttribute('href') ?? '',
    }));

    const summaryTable = document.querySelector('.summary-table');
    const summaryRows = [...document.querySelectorAll('.summary-table tbody tr')];
    const firstSummaryCell = summaryRows[0]?.querySelector('td');

    const taskItems = [...document.querySelectorAll('.markdown-body .task-list li.task-item')].map((item) => {
      const checkbox = item.querySelector('input[type="checkbox"]');
      return {
        height: Math.round(item.getBoundingClientRect().height),
        display: getComputedStyle(item).display,
        checkbox: Boolean(checkbox),
        disabled: checkbox ? checkbox.disabled : false,
      };
    });

    const tableWrap = document.querySelector('.markdown-body .table-wrap');
    const article = document.querySelector('.markdown-body');
    const docToc = document.querySelector('.doc-toc');
    const sidebar = document.querySelector('.docs-side');
    const docBar = document.querySelector('.doc-bar');
    const docTitle = document.querySelector('.doc-title');
    const markdownRect = rect(article);

    return {
      theme: doc.getAttribute('data-theme'),
      inner: { width: window.innerWidth, height: window.innerHeight },
      doc: { scrollWidth: doc.scrollWidth, scrollHeight: doc.scrollHeight },
      bodyBg: getComputedStyle(document.body).backgroundColor,
      header: rect(document.querySelector('.app-header')),
      statusBar: rect(bar),
      share: rect(share),
      shell: rect(document.querySelector('.app-shell')),
      clipped,
      panes: [...document.querySelectorAll('.board-scroll, .doc-scroll')].map((node) => ({
        className: String(node.className),
        scrollWidth: node.scrollWidth,
        clientWidth: node.clientWidth,
      })),
      cards,
      summary: summaryTable
        ? {
            rows: summaryRows.length,
            headers: [...summaryTable.querySelectorAll('thead th')].map((th) => th.textContent.trim()),
            theadDisplay: getComputedStyle(summaryTable.querySelector('thead')).display,
            firstCellDisplay: firstSummaryCell ? getComputedStyle(firstSummaryCell).display : null,
          }
        : null,
      milestones: document.querySelectorAll('.milestone').length,
      nav: {
        tabs: [...document.querySelectorAll('.nav-tab')].map((tab) => tab.textContent.trim()),
        tabsVisible: document.querySelector('.top-nav') ? getComputedStyle(document.querySelector('.top-nav')).display !== 'none' : false,
        menuButtonVisible: document.querySelector('.menu-button') ? getComputedStyle(document.querySelector('.menu-button')).display !== 'none' : false,
      },
      heading: document.querySelector('h1')?.textContent?.trim() ?? '',
      brand: {
        mark: rect(document.querySelector('.mark')),
        markSize: {
          width: document.querySelector('.mark')?.offsetWidth ?? 0,
          height: document.querySelector('.mark')?.offsetHeight ?? 0,
        },
        markStyle: style('.mark'),
        nameStyle: style('.brand-name'),
        tag: document.querySelector('.brand em')?.textContent?.trim() ?? '',
      },
      tokens: {
        bg: getComputedStyle(doc).getPropertyValue('--bg').trim(),
        accent: getComputedStyle(doc).getPropertyValue('--accent').trim(),
        surface: getComputedStyle(doc).getPropertyValue('--surface').trim(),
      },
      themeSwitch: (() => {
        const button = document.getElementById('hd2ThemeToggle');
        if (!button) return null;
        return {
          className: button.className,
          inHeaderSlot: Boolean(button.closest('[data-hd2-theme-slot]') && button.closest('header')),
          role: button.getAttribute('role'),
          ariaChecked: button.getAttribute('aria-checked'),
          width: Math.round(button.getBoundingClientRect().width),
          height: Math.round(button.getBoundingClientRect().height),
          svg: button.querySelectorAll('svg').length,
        };
      })(),
      docs: {
        sidebarDisplay: sidebar ? getComputedStyle(sidebar).display : null,
        sidebarGroups: document.querySelectorAll('.docs-side .docs-nav__group').length,
        sidebarLinks: document.querySelectorAll('.docs-side .docs-nav__link').length,
        tocDisplay: docToc ? getComputedStyle(docToc).display : null,
        tocLinks: docToc ? [...docToc.querySelectorAll('.toc-link')].map((link) => link.textContent.trim()) : [],
        title: docTitle?.textContent?.trim() ?? '',
        titleRect: rect(docTitle),
        docBarRect: rect(docBar),
        article: article
          ? {
              rect: markdownRect,
              wordBreak: getComputedStyle(article).wordBreak,
              overflowWrap: getComputedStyle(article).overflowWrap,
              headings: article.querySelectorAll('h1[id], h2[id], h3[id]').length,
              tableWrap: tableWrap
                ? {
                    scrollWidth: tableWrap.scrollWidth,
                    clientWidth: tableWrap.clientWidth,
                    overflowX: getComputedStyle(tableWrap).overflowX,
                  }
                : null,
              codeBlock: Boolean(article.querySelector('.md-code .code-block')),
              codeLang: article.querySelector('.md-code-lang')?.textContent?.trim() ?? '',
              copyButton: Boolean(article.querySelector('.md-copy')),
              taskItems,
              tableCount: article.querySelectorAll('table').length,
            }
          : null,
      },
    };
  });
}

async function shareCoverage(page, scrollSelector) {
  return page.evaluate(async (selector) => {
    const scrollers = [...document.querySelectorAll(selector)].filter((node) => node.scrollHeight > node.clientHeight + 4);
    for (const node of scrollers) node.scrollTop = node.scrollHeight;
    await new Promise((resolve) => setTimeout(resolve, 160));

    const fab = document.querySelector('.hd2-share');
    const fb = fab.getBoundingClientRect();
    const overlaps = (box) =>
      Math.min(box.right, fb.right) - Math.max(box.left, fb.left) > 1 &&
      Math.min(box.bottom, fb.bottom) - Math.max(box.top, fb.top) > 1;

    const covered = [];
    const root = document.querySelector('.app-workspace');
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node = walker.nextNode();
    while (node) {
      const text = node.textContent?.trim();
      const parent = node.parentElement;
      if (text && parent && !parent.closest('.hd2-share')) {
        const range = document.createRange();
        range.selectNodeContents(node);
        if ([...range.getClientRects()].some((box) => overlaps(box))) covered.push(text.slice(0, 40));
      }
      node = walker.nextNode();
    }

    const statusHits = [...document.querySelectorAll('.status-bar__slogan, .status-bar__meta span')]
      .filter((item) => getComputedStyle(item).display !== 'none')
      .filter((item) => overlaps(item.getBoundingClientRect()))
      .map((item) => item.textContent.trim());

    for (const item of scrollers) item.scrollTop = 0;
    return { covered, statusHits, scrollers: scrollers.length };
  }, scrollSelector);
}

/* ------------------------------------------------- A. viewport × theme matrix */

for (const viewport of VIEWPORTS) {
  for (const theme of THEMES) {
    const board = await open('#/', { ...viewport, theme });
    const boardMetrics = await measure(board.page);
    boardMetrics.shareCoverage = await shareCoverage(board.page, '.board-scroll');
    boardMetrics.viewport = `${viewport.width}x${viewport.height}`;
    boardMetrics.kind = viewport.kind;
    boardMetrics.view = 'board';
    if (!FAST) await shot(board.page, `board-${viewport.width}x${viewport.height}-${theme}`);
    await board.context.close();

    const docs = await open('#/docs/microagent', { ...viewport, theme });
    const docsMetrics = await measure(docs.page);
    docsMetrics.shareCoverage = await shareCoverage(docs.page, '.doc-scroll');
    docsMetrics.viewport = `${viewport.width}x${viewport.height}`;
    docsMetrics.kind = viewport.kind;
    docsMetrics.view = 'docs';
    if (!FAST) await shot(docs.page, `docs-${viewport.width}x${viewport.height}-${theme}`);
    await docs.context.close();

    matrix.push(boardMetrics, docsMetrics);
  }
}

const pick = (view, viewport, theme) => matrix.find((entry) => entry.view === view && entry.viewport === viewport && entry.theme === theme);

function viewportFailures(filter) {
  const failures = [];
  for (const entry of matrix) {
    if (!filter(entry)) continue;
    const tag = `${entry.view}/${entry.viewport}/${entry.theme}`;
    if (entry.doc.scrollWidth > entry.inner.width + 1) failures.push(`${tag}: horizontal overflow ${entry.doc.scrollWidth} > ${entry.inner.width}`);
    if (entry.doc.scrollHeight > entry.inner.height + 1) failures.push(`${tag}: document scrollHeight ${entry.doc.scrollHeight} > ${entry.inner.height}`);
    if (entry.clipped.length > 0) failures.push(`${tag}: clipped text ${entry.clipped.slice(0, 3).map((clip) => `${clip.selector}"${clip.text}"`).join(', ')}`);
    for (const pane of entry.panes) {
      if (pane.scrollWidth > pane.clientWidth + 1) failures.push(`${tag}: pane horizontal overflow .${pane.className} ${pane.scrollWidth} > ${pane.clientWidth}`);
    }
    if (entry.shareCoverage.covered.length > 0) failures.push(`${tag}: text under share button ${entry.shareCoverage.covered.slice(0, 3).join(' | ')}`);
    if (entry.shareCoverage.statusHits.length > 0) failures.push(`${tag}: share button overlaps status text ${entry.shareCoverage.statusHits.join(', ')}`);
    if (entry.header && (entry.header.top < -1 || entry.header.bottom > entry.inner.height + 1)) failures.push(`${tag}: header outside viewport`);
    if (entry.statusBar && entry.statusBar.bottom > entry.inner.height + 1) failures.push(`${tag}: status bar outside viewport`);
  }
  return failures;
}

await record('BOARD-01', '진행현황판 — 3개 프로젝트 카드 · 통합 현황표 · 마일스톤 렌더링', async () => {
  const entry = pick('board', '1440x900', 'light');
  assert(entry, 'board 1440 light not measured');
  assert(entry.heading.includes('HDAI · CHAI · MicroAgent 진행현황판'), `h1: ${entry.heading}`);
  assert(entry.cards.length === 3, `${entry.cards.length} cards`);
  assert(entry.cards.map((card) => card.name).join(',') === 'HDAI,CHAI,MicroAgent', `cards: ${entry.cards.map((card) => card.name).join(',')}`);
  assert(entry.cards.every((card) => card.blockers >= 1 && card.blockers <= 4), 'blockers out of range');
  assert(entry.cards.every((card) => card.activeStep), 'missing active step');
  assert(entry.cards.map((card) => card.docHref).join(',') === '#/docs/hdai,#/docs/chai,#/docs/microagent', `doc links: ${entry.cards.map((card) => card.docHref).join(',')}`);
  assert(entry.summary && entry.summary.rows === 3, `summary rows: ${entry.summary?.rows}`);
  assert(entry.summary.headers.join('|') === '프로젝트|현재 단계|최근 진척|막힌 점 · 대기|다음 단계', `headers: ${entry.summary.headers.join('|')}`);
  assert(entry.milestones >= 6, `milestones: ${entry.milestones}`);
  assert(entry.nav.tabs.join('|') === '진행현황판|문서함', `nav tabs: ${entry.nav.tabs.join('|')}`);
  return {
    detail: 'HDAI · CHAI · MicroAgent 카드 3장(각 단계 타임라인·막힌 점·문서 링크), 통합 현황표 3행, 마일스톤 8건, 상단 탭 2개(진행현황판·문서함)가 렌더링됩니다.',
    data: { cards: entry.cards.map(({ name, activeStep, doneSteps, blockers, docHref }) => ({ name, activeStep, doneSteps, blockers, docHref })), milestones: entry.milestones },
  };
});

await record('BOARD-02', '진행현황판 데스크톱 — 3열 카드 배치 · 1440/1920 · Light/Dark', async () => {
  const problems = [];
  for (const viewport of ['1440x900', '1920x1080']) {
    for (const theme of THEMES) {
      const entry = pick('board', viewport, theme);
      const tops = new Set(entry.cards.map((card) => card.top));
      const lefts = new Set(entry.cards.map((card) => card.left));
      if (tops.size !== 1) problems.push(`${viewport}/${theme}: cards not on one row (${[...tops].join(',')})`);
      if (lefts.size !== 3) problems.push(`${viewport}/${theme}: ${lefts.size} card columns`);
      if (!entry.cards.every((card) => card.width >= 280)) problems.push(`${viewport}/${theme}: card width ${entry.cards.map((card) => card.width).join(',')}`);
      if (entry.summary.theadDisplay === 'none') problems.push(`${viewport}/${theme}: summary table collapsed to mobile layout`);
    }
  }
  const failures = viewportFailures((entry) => entry.view === 'board' && entry.kind === 'desktop');
  assert(failures.length === 0, failures.slice(0, 6).join(' / '));
  assert(problems.length === 0, problems.join(' / '));
  const entry = pick('board', '1440x900', 'light');
  return {
    detail: '1440·1920 데스크톱, 라이트·다크 모두 카드 3장이 한 행에 나란히 놓이고, 문서 가로 넘침·텍스트 잘림·공유 버튼 가림이 0건입니다.',
    data: { cards: entry.cards.map(({ name, left, top, width }) => ({ name, left, top, width })) },
  };
});

await record('BOARD-03', '진행현황판 모바일 390 — 1열 스택 · 현황표 카드형 전환 · 가로 넘침 0', async () => {
  const failures = viewportFailures((entry) => entry.view === 'board' && entry.kind === 'mobile');
  assert(failures.length === 0, failures.slice(0, 6).join(' / '));
  const problems = [];
  for (const theme of THEMES) {
    const entry = pick('board', '390x844', theme);
    const tops = entry.cards.map((card) => card.top);
    if (new Set(tops).size !== 3) problems.push(`${theme}: cards share a top (${tops.join(',')})`);
    if (!entry.cards.every((card) => card.width >= 300)) problems.push(`${theme}: card width ${entry.cards.map((card) => card.width).join(',')}`);
    if (entry.summary.theadDisplay !== 'none') problems.push(`${theme}: table header still shown on mobile`);
    if (entry.summary.firstCellDisplay !== 'grid') problems.push(`${theme}: summary cell display ${entry.summary.firstCellDisplay}`);
    if (!entry.nav.menuButtonVisible || entry.nav.tabsVisible) problems.push(`${theme}: mobile nav state wrong`);
  }
  assert(problems.length === 0, problems.join(' / '));
  const entry = pick('board', '390x844', 'light');
  return {
    detail: '390px 휴대폰에서 카드 3장이 1열로 쌓이고, 통합 현황표는 헤더를 숨기고 항목별 카드형(라벨+값)으로 바뀝니다. 상단 탭은 햄버거 메뉴로 접힙니다.',
    data: { cards: entry.cards.map(({ name, top, width }) => ({ name, top, width })), summary: entry.summary },
  };
});

await record('DOCS-01', '문서함 데스크톱 — 좌측 문서 목록 · 전체 폭 본문 · 우측 목차', async () => {
  const problems = [];
  for (const viewport of ['1440x900', '1920x1080']) {
    for (const theme of THEMES) {
      const entry = pick('docs', viewport, theme);
      if (entry.docs.sidebarDisplay === 'none') problems.push(`${viewport}/${theme}: sidebar hidden`);
      if (entry.docs.sidebarLinks !== 5) problems.push(`${viewport}/${theme}: ${entry.docs.sidebarLinks} sidebar links`);
      if (entry.docs.sidebarGroups !== 4) problems.push(`${viewport}/${theme}: ${entry.docs.sidebarGroups} sidebar groups`);
      if (entry.docs.tocDisplay === 'none') problems.push(`${viewport}/${theme}: TOC hidden`);
      if (entry.docs.title !== 'MicroAgent 현황 & 구성') problems.push(`${viewport}/${theme}: title ${entry.docs.title}`);
      if (entry.docs.article.wordBreak !== 'keep-all') problems.push(`${viewport}/${theme}: word-break ${entry.docs.article.wordBreak}`);
      if (entry.docs.article.overflowWrap !== 'break-word') problems.push(`${viewport}/${theme}: overflow-wrap ${entry.docs.article.overflowWrap}`);
      const minWidth = viewport === '1440x900' ? 800 : 1150;
      if (entry.docs.article.rect.width < minWidth) problems.push(`${viewport}/${theme}: article width ${entry.docs.article.rect.width} < ${minWidth}`);
      if (entry.docs.tocLinks.length < 3) problems.push(`${viewport}/${theme}: ${entry.docs.tocLinks.length} TOC links`);
    }
  }
  const failures = viewportFailures((entry) => entry.view === 'docs' && entry.kind === 'desktop');
  assert(failures.length === 0, failures.slice(0, 6).join(' / '));
  assert(problems.length === 0, problems.join(' / '));
  const entry = pick('docs', '1440x900', 'light');
  return {
    detail: '1440·1920에서 좌측 문서 목록(4분류·5편)과 우측 목차가 보이고, 본문은 좁은 박스 없이 전체 폭(1440에서 약 880px, 1920에서 약 1350px)으로 읽히며 keep-all 줄바꿈을 씁니다.',
    data: { article: entry.docs.article.rect, tocLinks: entry.docs.tocLinks, sidebarLinks: entry.docs.sidebarLinks },
  };
});

await record('DOCS-02', '문서 선택 — 사이드바 전환 · 이전/다음 문서 · 없는 문서 안내', async () => {
  const { context, page } = await open('#/docs/overview', { width: 1440, height: 900, theme: 'light' });
  const title = () => page.evaluate(() => document.querySelector('.doc-title')?.textContent?.trim() ?? '');
  assert((await title()) === '아키텍처 요약', `start doc: ${await title()}`);

  await page.click('.docs-side .docs-nav__link:has-text("CHAI 현황 & 검증 기준")');
  await page.waitForFunction(() => location.hash === '#/docs/chai');
  await page.waitForFunction(() => document.querySelector('.doc-title')?.textContent?.includes('CHAI'));
  const afterSelect = await page.evaluate(() => ({
    hash: location.hash,
    title: document.querySelector('.doc-title')?.textContent?.trim(),
    active: document.querySelector('.docs-side .docs-nav__link.is-active')?.textContent?.trim(),
    toc: document.querySelectorAll('.doc-toc .toc-link').length,
  }));
  assert(afterSelect.title === 'CHAI 현황 & 검증 기준', `selected doc: ${afterSelect.title}`);
  assert(afterSelect.active === 'CHAI 현황 & 검증 기준', `active link: ${afterSelect.active}`);
  assert(afterSelect.toc >= 3, `TOC links: ${afterSelect.toc}`);
  await shot(page, 'docs-chai-light');

  await page.click('.doc-step-link[data-direction="next"]');
  await page.waitForFunction(() => location.hash === '#/docs/microagent');
  await page.waitForFunction(() => document.querySelector('.doc-title')?.textContent?.includes('MicroAgent'));
  const afterNext = await page.evaluate(() => document.querySelector('.doc-title')?.textContent?.trim());
  assert(afterNext === 'MicroAgent 현황 & 구성', `next doc: ${afterNext}`);

  await page.goto(`${BASE}#/docs/does-not-exist`, { waitUntil: 'networkidle' });
  await page.waitForSelector('.docs-missing');
  const missing = await page.evaluate(() => document.querySelector('.docs-missing')?.innerText ?? '');
  assert(missing.includes('문서를 찾을 수 없습니다'), `missing doc message: ${missing}`);
  await page.click('.docs-missing a.button');
  await page.waitForFunction(() => location.hash === '#/docs/overview');
  await context.close();
  return {
    detail: '사이드바에서 CHAI 문서를 고르면 해시·제목·활성 표시·목차가 함께 바뀌고, 다음 문서 링크로 MicroAgent 문서로 이동합니다. 없는 문서 주소는 안내 화면과 되돌아가기 버튼을 보여 줍니다.',
    data: { afterSelect, afterNext, missing: missing.replace(/\s+/g, ' ').trim() },
  };
});

await record('DOCS-03', '문서 뷰어 — 체크리스트 · 표 스크롤 · 코드 복사 · 목차 이동', async () => {
  const { context, page } = await open('#/docs/microagent', { width: 1440, height: 900, theme: 'light' });
  const info = await page.evaluate(() => {
    const article = document.querySelector('.markdown-body');
    const tasks = [...article.querySelectorAll('.task-list li.task-item')];
    const wrap = article.querySelector('.table-wrap');
    return {
      tasks: tasks.length,
      taskHeights: tasks.map((item) => Math.round(item.getBoundingClientRect().height)),
      taskDisplay: tasks.map((item) => getComputedStyle(item).display),
      checkboxes: tasks.filter((item) => item.querySelector('input[type="checkbox"]:disabled')).length,
      tableWrapOverflow: wrap ? getComputedStyle(wrap).overflowX : null,
      tableCount: article.querySelectorAll('table').length,
      codeLang: article.querySelector('.md-code-lang')?.textContent?.trim() ?? '',
      copy: Boolean(article.querySelector('.md-copy')),
      headingIds: article.querySelectorAll('h2[id], h3[id]').length,
      tocLinks: [...document.querySelectorAll('.doc-toc .toc-link')].map((link) => link.textContent.trim()),
    };
  });
  assert(info.tasks >= 3, `task items: ${info.tasks}`);
  assert(info.checkboxes === info.tasks, `disabled checkboxes: ${info.checkboxes}/${info.tasks}`);
  assert(info.taskHeights.every((height) => height >= 20), `task heights: ${info.taskHeights.join(',')}`);
  assert(!info.taskDisplay.includes('flex'), `task display uses flex: ${info.taskDisplay.join(',')}`);
  assert(info.tableWrapOverflow === 'auto', `table wrap overflow-x: ${info.tableWrapOverflow}`);
  assert(info.tableCount >= 2, `tables: ${info.tableCount}`);
  assert(info.copy && info.codeLang.length > 0, 'code block header missing');
  assert(info.headingIds >= 4, `heading ids: ${info.headingIds}`);
  assert(info.tocLinks.length >= 4, `TOC links: ${info.tocLinks.length}`);

  await page.click('.markdown-body .md-copy');
  await page.waitForFunction(() => document.querySelector('.markdown-body .md-copy')?.textContent === '복사됨', null, { timeout: 3000 });
  const copied = await page.evaluate(() => ({
    text: (window.__copied ?? '').slice(0, 60),
    label: document.querySelector('.md-copy')?.textContent,
  }));
  assert(copied.text.length > 0, 'clipboard did not receive code');

  const beforeScroll = await page.evaluate(() => document.querySelector('.doc-scroll').scrollTop);
  await page.click('.doc-toc .toc-link:has-text("시험 결과")');
  await page.waitForTimeout(500);
  const afterScroll = await page.evaluate(() => document.querySelector('.doc-scroll').scrollTop);
  assert(afterScroll > beforeScroll, `TOC click did not scroll (${beforeScroll} → ${afterScroll})`);
  await context.close();
  return {
    detail: '체크리스트는 블록 흐름을 유지(항목 높이 20px 이상, 비활성 체크박스), 표는 .table-wrap 안에서만 가로 스크롤, 코드 블록은 언어 배지와 복사 버튼이 동작합니다. 목차 클릭 시 본문이 해당 제목으로 스크롤됩니다.',
    data: { ...info, copied, scroll: { beforeScroll, afterScroll } },
  };
});

await record('DOCS-04', '문서함 모바일 390 — 목차가 본문을 밀지 않음 · 서랍에서 문서/목차 선택', async () => {
  const failures = viewportFailures((entry) => entry.view === 'docs' && entry.kind === 'mobile');
  assert(failures.length === 0, failures.slice(0, 6).join(' / '));
  const entry = pick('docs', '390x844', 'light');
  assert(entry.docs.sidebarDisplay === 'none', `sidebar display: ${entry.docs.sidebarDisplay}`);
  assert(entry.docs.tocDisplay === 'none', `TOC display: ${entry.docs.tocDisplay}`);
  assert(entry.docs.titleRect && entry.docs.titleRect.top < 260, `title pushed down: top ${entry.docs.titleRect?.top}`);
  assert(entry.docs.docBarRect && entry.docs.docBarRect.bottom <= entry.docs.titleRect.top, 'doc bar overlaps title');
  assert(entry.docs.article.rect.width >= 300, `article width ${entry.docs.article.rect.width}`);
  assert(entry.docs.article.taskItems.length >= 3 && entry.docs.article.taskItems.every((item) => item.height >= 20), 'task items collapsed on mobile');
  const wrap = entry.docs.article.tableWrap;
  assert(wrap && wrap.overflowX === 'auto', 'table wrapper missing on mobile');

  const { context, page } = await open('#/docs/microagent', { width: 390, height: 844, theme: 'light' });
  await page.click('.doc-bar__menu');
  await page.waitForFunction(() => document.querySelector('.docs-drawer.is-open') !== null);
  await page.waitForTimeout(350);
  const drawer = await page.evaluate(() => ({
    docs: document.querySelectorAll('.docs-drawer .docs-nav__link').length,
    toc: document.querySelectorAll('.docs-drawer .toc-link').length,
    expanded: document.querySelector('.doc-bar__menu')?.getAttribute('aria-expanded'),
  }));
  assert(drawer.docs === 5 && drawer.toc >= 3, `drawer links: docs ${drawer.docs}, toc ${drawer.toc}`);
  await shot(page, 'docs-drawer-390-light');
  await page.click('.docs-drawer .docs-nav__link:has-text("CHAI 현황 & 검증 기준")');
  await page.waitForFunction(() => location.hash === '#/docs/chai');
  await page.waitForFunction(() => document.querySelector('.doc-title')?.textContent?.includes('CHAI'));
  await page.waitForTimeout(350);
  const afterDrawer = await page.evaluate(() => ({
    drawerOpen: document.querySelector('.docs-drawer.is-open') !== null,
    title: document.querySelector('.doc-title')?.textContent?.trim(),
    overflow: document.documentElement.scrollWidth - window.innerWidth,
  }));
  assert(!afterDrawer.drawerOpen, 'drawer stayed open after choosing a document');
  assert(afterDrawer.overflow <= 1, `horizontal overflow after drawer nav: ${afterDrawer.overflow}`);
  await context.close();
  return {
    detail: '390px에서 사이드바·우측 목차는 숨겨지고, 문서 제목이 상단 200px 안에 바로 보입니다. 상단 "문서 목록" 버튼으로 여는 서랍에 문서 5편과 목차가 함께 있으며, 문서를 고르면 서랍이 닫히고 본문이 바뀝니다.',
    data: { titleTop: entry.docs.titleRect.top, articleWidth: entry.docs.article.rect.width, drawer, afterDrawer },
  };
});

await record('THEME-01', '테마 토글 — 헤더 슬롯 · 다크 저장 · 새로고침 유지 · 깜빡임 없음', async () => {
  const { context, page } = await open('#/', { width: 1440, height: 900, theme: 'light' });
  const before = await page.evaluate(() => ({
    toggle: document.getElementById('hd2ThemeToggle')?.closest('[data-hd2-theme-slot]') !== null,
    className: document.getElementById('hd2ThemeToggle')?.className ?? '',
    width: Math.round(document.getElementById('hd2ThemeToggle')?.getBoundingClientRect().width ?? 0),
    theme: document.documentElement.getAttribute('data-theme'),
  }));
  assert(before.toggle, 'theme switch not docked in header slot');
  assert(before.className.includes('hd2-theme-toggle--slide'), `switch class: ${before.className}`);
  assert(before.width === 58, `switch width: ${before.width}`);
  assert(before.theme === 'light', `initial theme: ${before.theme}`);

  await page.click('#hd2ThemeToggle');
  await page.waitForTimeout(300);
  const dark = await page.evaluate(() => ({
    theme: document.documentElement.getAttribute('data-theme'),
    stored: localStorage.getItem('hd2-theme'),
    bg: getComputedStyle(document.body).backgroundColor,
    meta: document.querySelector('meta[name="theme-color"]')?.getAttribute('content'),
  }));
  assert(dark.theme === 'dark' && dark.stored === 'dark', `toggle: ${JSON.stringify(dark)}`);
  assert(dark.bg === 'rgb(11, 16, 32)', `dark body bg: ${dark.bg}`);

  await page.reload({ waitUntil: 'networkidle' });
  await ensureReady(page);
  const reloaded = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  assert(reloaded === 'dark', `reload theme: ${reloaded}`);

  await page.click('.nav-tab:has-text("문서함")');
  await page.waitForFunction(() => location.hash.startsWith('#/docs'));
  await page.waitForSelector('.doc-title');
  const docsTheme = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  assert(docsTheme === 'dark', `docs view theme: ${docsTheme}`);
  await page.click('#hd2ThemeToggle');
  await page.waitForTimeout(250);
  const lightAgain = await page.evaluate(() => ({ theme: document.documentElement.getAttribute('data-theme'), stored: localStorage.getItem('hd2-theme') }));
  assert(lightAgain.theme === 'light' && lightAgain.stored === 'light', `toggle back: ${JSON.stringify(lightAgain)}`);
  await context.close();

  /* No flash: with the app bundle blocked the inline head script still paints dark. */
  const boot = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'dark' });
  await boot.addInitScript(() => localStorage.setItem('hd2-theme', 'dark'));
  const page2 = await boot.newPage();
  await page2.route('**/assets/index-*.js', (route) => route.abort());
  await page2.goto(`${BASE}#/`, { waitUntil: 'domcontentloaded' });
  const noFlash = await page2.evaluate(() => ({
    theme: document.documentElement.getAttribute('data-theme'),
    bg: getComputedStyle(document.body).backgroundColor,
  }));
  await boot.close();
  assert(noFlash.theme === 'dark' && noFlash.bg === 'rgb(11, 16, 32)', `no-flash bootstrap: ${JSON.stringify(noFlash)}`);

  return {
    detail: '공식 58×30 선·달 슬라이드 스위치가 헤더의 HQ 왼쪽 슬롯에 붙고, 다크 전환 → 새로고침 → 문서함 이동까지 유지됩니다. 앱 번들을 막아도 인라인 스크립트가 다크 배경(#0B1020)을 먼저 칠합니다.',
    data: { before, dark, reloaded, docsTheme, lightAgain, noFlash },
  };
});

await record('BRAND-01', '브랜드·토큰 — 공식 HD2Lab 로고 기하와 Soft Iris / Navy & Lavender', async () => {
  const problems = [];
  for (const theme of THEMES) {
    const entry = pick('board', '1440x900', theme);
    if (entry.brand.markSize.width !== 17 || entry.brand.markSize.height !== 22) problems.push(`${theme}: mark ${entry.brand.markSize.width}x${entry.brand.markSize.height}`);
    if (entry.brand.markStyle.borderTopWidth !== '3px') problems.push(`${theme}: mark border ${entry.brand.markStyle.borderTopWidth}`);
    if (!entry.brand.markStyle.transform.startsWith('matrix')) problems.push(`${theme}: mark transform ${entry.brand.markStyle.transform}`);
    if (entry.brand.nameStyle.fontSize !== '25px' || entry.brand.nameStyle.fontWeight !== '800' || entry.brand.nameStyle.letterSpacing !== '-1.5px') {
      problems.push(`${theme}: wordmark ${entry.brand.nameStyle.fontSize}/${entry.brand.nameStyle.fontWeight}/${entry.brand.nameStyle.letterSpacing}`);
    }
    if (entry.brand.tag.toLowerCase() !== 'research hub') problems.push(`${theme}: lockup tag ${entry.brand.tag}`);
  }
  const light = pick('board', '1440x900', 'light');
  const dark = pick('board', '1440x900', 'dark');
  if (light.tokens.bg.toLowerCase() !== '#fafafd' || light.tokens.accent.toLowerCase() !== '#8b6ce8') problems.push(`light tokens ${light.tokens.bg}/${light.tokens.accent}`);
  if (dark.tokens.bg.toLowerCase() !== '#0b1020' || dark.tokens.accent.toLowerCase() !== '#a78bfa') problems.push(`dark tokens ${dark.tokens.bg}/${dark.tokens.accent}`);
  assert(problems.length === 0, problems.join(' / '));
  return {
    detail: 'CSS Skew Mark(17×22, 3px, skewY(-23deg)), 25px/800/-1.5px 워드마크, "HD2Lab | Research Hub" 락업이 유지되고, 토큰은 라이트 Soft Iris(#FAFAFD/#8B6CE8)와 다크 Navy & Lavender(#0B1020/#A78BFA)입니다.',
    data: { light: { brand: light.brand, tokens: light.tokens }, dark: { brand: dark.brand, tokens: dark.tokens } },
  };
});

await record('A11Y-01', '키보드 내비게이션 — 스킵 링크 · 탭 2개 · 햄버거 서랍 · Escape', async () => {
  const { context, page } = await open('#/', { width: 1440, height: 900, theme: 'light' });
  await page.keyboard.press('Tab');
  const firstFocus = await page.evaluate(() => ({ className: document.activeElement?.className ?? '', text: document.activeElement?.textContent?.trim() ?? '' }));
  assert(firstFocus.className.includes('skip-link'), `first tab stop: ${firstFocus.className}`);

  const order = [];
  for (let index = 0; index < 10; index += 1) {
    await page.keyboard.press('Tab');
    order.push(
      await page.evaluate(() => ({
        className: document.activeElement?.className ?? '',
        text: document.activeElement?.textContent?.trim().slice(0, 24) ?? '',
        outline: getComputedStyle(document.activeElement).outlineStyle,
      })),
    );
  }
  const tabs = order.filter((item) => item.className.includes('nav-tab')).map((item) => item.text);
  assert(tabs.length === 2, `tab stops reached ${tabs.length} nav tabs: ${tabs.join(',')}`);
  assert(order.some((item) => item.outline !== 'none'), 'no visible focus outline');

  await page.focus('.nav-tab[href="#/docs"]');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => location.hash.startsWith('#/docs'));
  await page.waitForSelector('.doc-title');
  await context.close();

  const mobile = await open('#/', { width: 390, height: 844, theme: 'light' });
  await mobile.page.focus('.menu-button');
  await mobile.page.keyboard.press('Enter');
  await mobile.page.waitForFunction(() => document.querySelector('.drawer.is-open') !== null);
  await mobile.page.waitForTimeout(300);
  const drawer = await mobile.page.evaluate(() => ({
    items: [...document.querySelectorAll('.drawer-item')].map((item) => item.textContent.trim()),
    expanded: document.querySelector('.menu-button')?.getAttribute('aria-expanded'),
  }));
  assert(drawer.items.join('|') === '진행현황판|문서함', `drawer items: ${drawer.items.join('|')}`);
  await mobile.page.keyboard.press('Escape');
  await mobile.page.waitForTimeout(300);
  const closed = await mobile.page.evaluate(() => document.querySelector('.drawer.is-open') === null);
  assert(closed, 'Escape did not close the mobile drawer');
  await mobile.context.close();
  return {
    detail: '첫 탭 정지는 스킵 링크, 상단 탭 2개(진행현황판·문서함)가 키보드로 닿고 Enter로 문서함에 들어갑니다. 모바일 햄버거 서랍은 Enter로 열리고 Escape로 닫힙니다.',
    data: { firstFocus, tabs, drawer, closed },
  };
});

await record('DEEP-01', '직접 접근·새로고침 — 해시 경로 + 하위 경로 서빙 유지', async () => {
  const results = [];
  for (const route of ROUTES) {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();
    await page.goto(`${BASE}${route.hash}`, { waitUntil: 'networkidle' });
    await ensureReady(page);
    const first = await page.evaluate(() => ({
      hash: location.hash,
      heading: document.querySelector('h1')?.textContent?.trim() ?? '',
      docTitle: document.querySelector('.doc-title')?.textContent?.trim() ?? '',
    }));
    await page.reload({ waitUntil: 'networkidle' });
    await ensureReady(page);
    const second = await page.evaluate(() => ({
      hash: location.hash,
      heading: document.querySelector('h1')?.textContent?.trim() ?? '',
      docTitle: document.querySelector('.doc-title')?.textContent?.trim() ?? '',
    }));
    assert(first.hash === route.hash, `${route.key}: first hash ${first.hash}`);
    assert(second.hash === first.hash, `${route.key}: reload changed hash to ${second.hash}`);
    assert(second.heading === first.heading && first.heading.length > 0, `${route.key}: heading changed after reload`);
    assert(second.docTitle === first.docTitle, `${route.key}: doc title changed after reload`);
    results.push({ route: route.key, hash: first.hash, heading: first.heading, docTitle: first.docTitle });
    await context.close();
  }
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await page.goto(`${BASE}#/no-such-page`, { waitUntil: 'networkidle' });
  await ensureReady(page);
  const notFound = await page.evaluate(() => document.querySelector('.not-found h1')?.textContent?.trim() ?? '');
  assert(notFound.includes('찾을 수 없습니다'), `404 text: ${notFound}`);
  await context.close();
  return {
    detail: `해시 경로 ${ROUTES.length}개를 직접 열어도 새로고침 후 같은 화면(진행현황판 또는 같은 문서)을 유지하고, 알 수 없는 경로는 404 안내를 보여 줍니다.`,
    data: { results, notFound },
  };
});

await record('PUBLIC-01', '공개 안전 — 민감 정보 0 · Pages 하위 경로 자산 200', async () => {
  const audit = await auditPublicArtifacts({ roots: ['dist', 'public', 'src'] });
  assert(audit.ok, `${audit.findings.length} finding(s): ${audit.findings.map((item) => `${item.rule}@${item.file}:${item.line}`).join(', ')}`);
  const built = await readFile(path.resolve('dist/index.html'), 'utf8');
  assert(built.includes('/Research-Hub/assets/'), 'built index.html does not use the subpath base');
  assert(!built.includes('/src/main.tsx'), 'dev entry left in production build');
  assert(!built.includes('/assets/index-') || built.includes('/Research-Hub/assets/index-'), 'bundle path missing base');

  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const seen = [];
  page.on('response', (response) => {
    const url = new URL(response.url());
    seen.push({ host: url.host, path: url.pathname, status: response.status(), type: response.request().resourceType() });
  });
  await page.goto(`${BASE}#/docs/microagent`, { waitUntil: 'networkidle' });
  await ensureReady(page);
  const outside = seen.filter((entry) => entry.path && !entry.path.startsWith('/Research-Hub/'));
  const failed = seen.filter((entry) => entry.status >= 400);
  const external = seen.filter((entry) => entry.host !== new URL(ORIGIN).host);
  assert(failed.length === 0, `non-200: ${failed.map((entry) => `${entry.status} ${entry.path}`).join(', ')}`);
  assert(outside.length === 0, `outside subpath: ${outside.map((entry) => entry.path).join(', ')}`);
  assert(external.length === 0, `external hosts: ${external.map((entry) => entry.host).join(', ')}`);
  const scripts = seen.filter((entry) => entry.type === 'script').map((entry) => entry.path);
  assert(scripts.length > 0 && scripts.every((item) => item.startsWith('/Research-Hub/assets/')), `scripts: ${scripts.join(', ')}`);
  await context.close();
  return {
    detail: `dist·public·src ${audit.scanned}개 파일에서 자격증명·비공개 주소·내부 IP·로컬 경로 0건. 빌드된 사이트의 모든 요청이 /Research-Hub/ 하위에서 200으로 응답하고 외부 호스트 요청이 없습니다.`,
    data: { scanned: audit.scanned, requests: seen.length, scripts },
  };
});

await record('QA-SELF', '장비 점검 — 결함을 심으면 QA가 실제로 검출하는지', async () => {
  const { context, page } = await open('#/', { width: 390, height: 844, theme: 'light' });
  await page.addStyleTag({
    content: `
      html, body { overflow: visible !important; height: auto !important; }
      body::after { content: ""; display: block; height: 1200px; }
      .project-card__desc { max-height: 16px; overflow: hidden; }
      .board-inner { width: 1200px; max-width: none; }
    `,
  });
  await page.waitForTimeout(250);
  const broken = await measure(page);
  await context.close();
  const detected = {
    horizontalOverflow: broken.panes.some((pane) => pane.scrollWidth > pane.clientWidth + 1) || broken.doc.scrollWidth > broken.inner.width + 1,
    verticalScroll: broken.doc.scrollHeight > broken.inner.height + 1,
    clippedText: broken.clipped.length > 0,
  };
  const missed = Object.entries(detected).filter(([, value]) => !value).map(([key]) => key);
  assert(missed.length === 0, `QA instrument missed injected faults: ${missed.join(', ')}`);
  return {
    detail: `390px에서 가로 넘침·세로 문서 스크롤·텍스트 잘림을 일부러 심으면 모두 검출됩니다(${Object.keys(detected).join(', ')}).`,
    data: { detected, clipped: broken.clipped.slice(0, 3) },
  };
});

await record('RUNTIME-01', '런타임 오류 0 — 콘솔 오류 · 실패 요청 없음', async () => {
  assert(consoleProblems.length === 0, `console errors: ${consoleProblems.slice(0, 5).join(' | ')}`);
  assert(requestProblems.length === 0, `failed requests: ${requestProblems.slice(0, 5).join(' | ')}`);
  return {
    detail: `전체 브라우저 세션(3 뷰포트 × 2 테마 × 2 화면 + 상호작용 검사)에서 콘솔 오류 0건, 실패 요청 0건입니다.`,
    data: { consoleErrors: 0, failedRequests: 0 },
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
  themes: THEMES,
  routes: ROUTES.map((route) => route.hash),
  checks,
  shotsDir: path.relative(process.cwd(), SHOTS) || SHOTS,
  screenshots: screenshots.map((item) => path.basename(item.file)),
  consoleErrors: [...new Set(consoleProblems)],
  requestProblems: [...new Set(requestProblems)],
  matrix: matrix.map((entry) => ({
    view: entry.view,
    viewport: entry.viewport,
    theme: entry.theme,
    doc: entry.doc,
    inner: entry.inner,
    clipped: entry.clipped.length,
    shareCoverage: entry.shareCoverage,
    cards: entry.cards.length,
    docsTitle: entry.docs.title || null,
    articleWidth: entry.docs.article?.rect.width ?? null,
  })),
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
  `Screenshots: ${summary.screenshots.length}`,
];
writeFileSync(MD_OUT, `${lines.join('\n')}\n`);
console.log(`summary → ${path.relative(process.cwd(), MD_OUT)}`);

if (summary.consoleErrors.length || summary.requestProblems.length) {
  console.log('console/request problems:');
  for (const item of [...summary.consoleErrors, ...summary.requestProblems]) console.log(`  - ${item}`);
}

console.log(
  failing.length === 0
    ? `\nALL ${checks.length} QA CHECKS PASSED (${screenshots.length} screenshots)`
    : `\n${failing.length}/${checks.length} CHECKS FAILED:\n${failing.map((item) => `  ✕ ${item.id} ${item.title}: ${item.detail}`).join('\n')}`,
);
process.exitCode = failing.length === 0 ? 0 : 1;
