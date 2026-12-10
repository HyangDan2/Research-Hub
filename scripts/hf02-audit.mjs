#!/usr/bin/env node
/**
 * WO-RH-HF02 workspace-occupancy audit.
 *
 *   node scripts/hf02-audit.mjs --phase=before|after [--full] [--shots=<dir>] [--json=<file>]
 *
 * Serves `dist/` under the GitHub Pages subpath, drives Chromium through the
 * HF02 browser matrix and records, per route × viewport × theme:
 *   - fixed left sidebar share of the viewport (target 0%)
 *   - main workspace width / height share (desktop ≥95% / ≥80%, mobile ≥70%)
 *   - main workspace geometry shift when a drawer opens (target 0px)
 *   - global navigation reachability (target 0 inaccessible)
 *   - collection list page size and latest-first ordering (target ≤10, desc)
 *
 * Screenshots and JSON land under docs/qa/hf02/<phase>/; the same files are
 * copied to /workspace/downloads/research-hub-hf02/ for the owner.
 */
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, copyFileSync, statSync, writeFileSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { CHROMIUM_EXECUTABLE, LAUNCH_ARGS } from './lib/browser-env.mjs';
import { chromium } from 'playwright-core';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};
const PHASE = arg('phase', 'after');
const FULL = argv.includes('--full');
const SHOTS = path.resolve(arg('shots', `docs/qa/hf02/${PHASE}/shots`));
const JSON_OUT = path.resolve(arg('json', `docs/qa/hf02/${PHASE}/occupancy.json`));
const DIST = path.resolve('dist');
if (!existsSync(path.join(DIST, 'index.html'))) {
  console.error('dist/index.html not found — run `npm run build` first.');
  process.exit(1);
}
mkdirSync(SHOTS, { recursive: true });
mkdirSync(path.dirname(JSON_OUT), { recursive: true });

const VIEWPORTS = [
  { name: '1920x1080', width: 1920, height: 1080, kind: 'desktop' },
  { name: '1440x900', width: 1440, height: 900, kind: 'desktop' },
  { name: '1366x768', width: 1366, height: 768, kind: 'desktop' },
  { name: '1280x720', width: 1280, height: 720, kind: 'desktop' },
  { name: '768x1024', width: 768, height: 1024, kind: 'tablet' },
  { name: '430x932', width: 430, height: 932, kind: 'mobile' },
  { name: '390x844', width: 390, height: 844, kind: 'mobile' },
  { name: '320x568', width: 320, height: 568, kind: 'mobile' },
  { name: '844x390', width: 844, height: 390, kind: 'landscape', orientation: 'landscape' },
];

const ROUTES = [
  { key: 'overview', hash: '#/overview' },
  { key: 'research', hash: '#/research/R-001' },
  { key: 'benchmarks', hash: '#/benchmarks/R-004' },
  { key: 'publications', hash: '#/publications' },
  { key: 'evidence', hash: '#/evidence/R-004' },
  { key: 'roadmap', hash: '#/roadmap' },
];

/** Before/after comparison pairs: desktop + mobile, both themes. */
const COMPARE_VIEWPORTS = VIEWPORTS.filter((v) => ['1440x900', '390x844'].includes(v.name));
/** Full matrix shots: every viewport, both themes, four representative routes. */
const MATRIX_ROUTES = ['overview', 'research', 'benchmarks', 'publications'];

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.ttf': 'font/ttf',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
};

const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url ?? '/').split('?')[0]);
  if (!urlPath.startsWith('/Research-Hub/')) {
    res.writeHead(302, { location: '/Research-Hub/' }).end();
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

const browser = await chromium.launch({ executablePath: CHROMIUM_EXECUTABLE, args: LAUNCH_ARGS });

async function open(route, viewport, theme) {
  const context = await browser.newContext({
    viewport: { width: viewport.width, height: viewport.height },
    colorScheme: theme,
    hasTouch: viewport.width < 900,
    isMobile: viewport.kind === 'mobile' && viewport.width < 500,
  });
  await context.addInitScript((value) => {
    try {
      localStorage.setItem('hd2-theme', value);
    } catch {
      /* storage disabled */
    }
  }, theme);
  const page = await context.newPage();
  const consoleProblems = [];
  page.on('console', (message) => {
    if (message.type() === 'error') consoleProblems.push(message.text());
  });
  page.on('pageerror', (error) => consoleProblems.push(`pageerror: ${error.message}`));
  await page.goto(`${BASE}${route.hash}`, { waitUntil: 'networkidle' });
  await page.waitForSelector('.app-shell');
  await page.waitForFunction(() => !document.querySelector('.data-state[role="status"]'), null, { timeout: 20000 });
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(320);
  return { context, page, consoleProblems };
}

/** Geometry + contract probes evaluated in the page. */
async function probe(page) {
  return page.evaluate(() => {
    const box = (element) => {
      if (!element) return null;
      const rect = element.getBoundingClientRect();
      return {
        left: Math.round(rect.left),
        top: Math.round(rect.top),
        width: Math.round(rect.width),
        height: Math.round(rect.height),
        right: Math.round(rect.right),
        bottom: Math.round(rect.bottom),
      };
    };
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const style = (element) => (element ? getComputedStyle(element) : null);
    const visible = (element) => {
      if (!element) return false;
      const computed = getComputedStyle(element);
      const rect = element.getBoundingClientRect();
      return computed.display !== 'none' && computed.visibility !== 'hidden' && rect.width > 0 && rect.height > 0;
    };

    const workspace = document.querySelector('.workspace');
    const main =
      document.querySelector('[data-main]') ??
      document.querySelector('.workspace-main') ??
      workspace;
    const mainBox = box(main);
    /* Inner content box: the same KPI measured without the page padding, so a
       generous gutter cannot hide a narrow workspace. */
    const contentBox = box(document.querySelector('.workspace-main'));

    const panels = [...document.querySelectorAll('.context-panel')];
    const staticPanels = panels.filter((panel) => {
      const computed = getComputedStyle(panel);
      return computed.position !== 'fixed' && visible(panel);
    });
    const fixedSidebarWidth = staticPanels.reduce((sum, panel) => sum + panel.getBoundingClientRect().width, 0);

    const workspaceBox = box(workspace);
    const padding = workspaceBox
      ? {
          left: Math.round(mainBox ? mainBox.left - 0 : 0),
        }
      : null;

    const navLabels = ['Overview', 'Research', 'Benchmarks', 'Publications', 'Evidence', 'Roadmap'];
    const reachable = new Set();
    for (const anchor of document.querySelectorAll('.top-nav a')) {
      if (visible(anchor)) reachable.add(anchor.textContent.trim());
    }
    /* A link inside the closed menu drawer is still reachable through the menu button. */
    const menuButton = document.querySelector('.menu-button');
    if (menuButton && visible(menuButton)) {
      for (const anchor of document.querySelectorAll('.drawer-nav a, .drawer__panel a[href^="#/"]')) {
        reachable.add(anchor.textContent.trim());
      }
    }
    const inaccessibleNav = navLabels.filter((label) => !reachable.has(label));

    const collections = [...document.querySelectorAll('[data-hf02-collection]')].map((list) => {
      const items = [...list.querySelectorAll('[data-hf02-item]')];
      const dates = items.map((item) => item.getAttribute('data-updated') || '');
      return {
        name: list.getAttribute('data-hf02-collection'),
        rendered: items.length,
        pageSize: Number(list.getAttribute('data-page-size') || '0') || null,
        pagination: (() => {
          const nav = list.parentElement?.querySelector('[data-hf02-pagination]') ?? document.querySelector('[data-hf02-pagination]');
          return nav
            ? {
                page: Number(nav.getAttribute('data-page')),
                pages: Number(nav.getAttribute('data-pages')),
                total: Number(nav.getAttribute('data-total')),
                size: Number(nav.getAttribute('data-page-size')),
                text: (nav.textContent ?? '').replace(/\s+/g, ' ').trim().slice(0, 40),
              }
            : null;
        })(),
        dates,
      };
    });

    return {
      viewport: { width: vw, height: vh },
      theme: document.documentElement.getAttribute('data-theme'),
      header: box(document.querySelector('.app-header')),
      headerRows: (() => {
        const header = document.querySelector('.app-header');
        if (!header) return null;
        const tops = new Set(
          [...header.children]
            .filter((child) => visible(child))
            .map((child) => Math.round(child.getBoundingClientRect().top)),
        );
        return tops.size;
      })(),
      main: mainBox,
      content: contentBox,
      mainWidthPct: mainBox ? +((mainBox.width / vw) * 100).toFixed(1) : null,
      mainHeightPct: mainBox ? +((mainBox.height / vh) * 100).toFixed(1) : null,
      contentWidthPct: contentBox ? +((contentBox.width / vw) * 100).toFixed(1) : null,
      contentHeightPct: contentBox ? +((contentBox.height / vh) * 100).toFixed(1) : null,
      fixedSidebarPct: +((fixedSidebarWidth / vw) * 100).toFixed(1),
      staticSidebarCount: staticPanels.length,
      workspacePadding: padding,
      nav: {
        headerTabsVisible: [...document.querySelectorAll('.top-nav a')].filter(visible).length,
        menuButtonVisible: visible(document.querySelector('.menu-button')),
        inaccessible: inaccessibleNav,
      },
      contextToggle: box(document.querySelector('[data-context-open], .context-toggle')),
      contextBar: box(document.querySelector('[data-context-bar]')),
      hero: box(document.querySelector('.overview-hero')),
      docScroll: (() => {
        const root = document.documentElement;
        return { scrollWidth: root.scrollWidth, scrollHeight: root.scrollHeight, overflowY: getComputedStyle(root).overflowY };
      })(),
      collections,
      itemsPerPageMax: collections.reduce((max, entry) => Math.max(max, entry.rendered || 0), 0),
    };
  });
}

async function drawerShift(page, openerSelector) {
  const before = await page.evaluate(() => {
    const main = document.querySelector('[data-main], .workspace-main, .workspace');
    const rect = main.getBoundingClientRect();
    return { left: rect.left, top: rect.top, width: rect.width, height: rect.height, scrollY: window.scrollY };
  });
  const opener = page.locator(openerSelector).first();
  if ((await opener.count()) === 0) return { skipped: true };
  if (!(await opener.isVisible())) return { skipped: true };
  try {
    await opener.click();
  } catch (error) {
    return { skipped: true, error: error instanceof Error ? error.message.split('\n')[0] : String(error) };
  }
  await page.waitForTimeout(380);
  const after = await page.evaluate(() => {
    const main = document.querySelector('[data-main], .workspace-main, .workspace');
    const rect = main.getBoundingClientRect();
    return { left: rect.left, top: rect.top, width: rect.width, height: rect.height, scrollY: window.scrollY };
  });
  const drawerOpen = await page.evaluate(
    () => Boolean(document.querySelector('.context-panel.is-open, [data-drawer="nav"].is-open, .drawer.is-open')),
  );
  await page.keyboard.press('Escape').catch(() => undefined);
  await page.waitForTimeout(260);
  let closed = await page.evaluate(() => !document.querySelector('.context-panel.is-open, .drawer.is-open'));
  if (!closed) {
    await page.evaluate(() => {
      const close = document.querySelector('.context-panel.is-open .context-close, .drawer.is-open .drawer__close');
      if (close instanceof HTMLElement) close.click();
    });
    await page.waitForTimeout(260);
    closed = await page.evaluate(() => !document.querySelector('.context-panel.is-open, .drawer.is-open'));
  }
  return {
    skipped: false,
    drawerOpen,
    closedByEscape: closed,
    delta: {
      left: Math.round(after.left - before.left),
      top: Math.round(after.top - before.top),
      width: Math.round(after.width - before.width),
      height: Math.round(after.height - before.height),
      scroll: Math.round(after.scrollY - before.scrollY),
    },
  };
}

const results = [];

async function capture(route, viewport, theme, { shoot = true, file = 'png' } = {}) {
  const { context, page, consoleProblems } = await open(route, viewport, theme);
  const measurement = await probe(page);
  let shotPath = null;
  if (shoot) {
    shotPath = path.join(SHOTS, `${PHASE}-${route.key}-${viewport.name}-${theme}.${file === 'jpeg' ? 'jpg' : 'png'}`);
    if (file === 'jpeg') await page.screenshot({ path: shotPath, type: 'jpeg', quality: 72 });
    else await page.screenshot({ path: shotPath });
  }
  const contextDrawer = await drawerShift(page, '[data-context-open], .context-toggle');
  const navDrawer = await drawerShift(page, '.menu-button');
  await context.close();
  const record = {
    phase: PHASE,
    route: route.key,
    hash: route.hash,
    viewport: viewport.name,
    kind: viewport.kind,
    theme,
    ...measurement,
    contextDrawer,
    navDrawer,
    consoleProblems: [...new Set(consoleProblems)].slice(0, 5),
    shot: shotPath ? path.relative(process.cwd(), shotPath) : null,
  };
  results.push(record);
  process.stdout.write(
    `${PHASE} ${route.key} ${viewport.name} ${theme} · main ${record.mainWidthPct}%×${record.mainHeightPct}% · sidebar ${record.fixedSidebarPct}% · shift ${JSON.stringify(contextDrawer.delta ?? {})}\n`,
  );
  return record;
}

const compareRoutes = FULL ? ROUTES : ROUTES;
for (const viewport of VIEWPORTS) {
  for (const theme of ['light', 'dark']) {
    for (const route of ROUTES) {
      const isCompare = COMPARE_VIEWPORTS.includes(viewport);
      const isMatrix = MATRIX_ROUTES.includes(route.key);
      if (!isCompare && !(FULL && isMatrix)) continue;
      if (!isCompare && theme === 'dark' && !isMatrix) continue;
      await capture(route, viewport, theme, { file: isCompare ? 'png' : 'jpeg' });
    }
  }
}

writeFileSync(
  JSON_OUT,
  `${JSON.stringify(
    {
      phase: PHASE,
      generatedAt: new Date().toISOString(),
      base: BASE,
      chromium: CHROMIUM_EXECUTABLE,
      records: results,
      summary: summarize(results),
    },
    null,
    2,
  )}\n`,
);

function summarize(records) {
  const summary = { count: records.length, failures: [] };
  for (const record of records) {
    const problems = [];
    if (record.fixedSidebarPct > 0) problems.push(`fixed sidebar ${record.fixedSidebarPct}%`);
    if (record.kind === 'desktop' && record.mainWidthPct < 95) problems.push(`main width ${record.mainWidthPct}% < 95%`);
    if (record.contentWidthPct !== null && record.contentWidthPct < 95) problems.push(`content width ${record.contentWidthPct}% < 95%`);
    if (record.kind === 'desktop' && record.mainHeightPct < 80) problems.push(`main height ${record.mainHeightPct}% < 80%`);
    if (record.kind !== 'desktop' && record.mainHeightPct < 70) problems.push(`main height ${record.mainHeightPct}% < 70%`);
    if (record.nav.inaccessible.length) problems.push(`nav inaccessible: ${record.nav.inaccessible.join(',')}`);
    if (record.itemsPerPageMax > 10) problems.push(`list page size ${record.itemsPerPageMax} > 10`);
    const shift = record.contextDrawer.delta;
    if (shift && Math.max(Math.abs(shift.width), Math.abs(shift.height), Math.abs(shift.left), Math.abs(shift.top)) > 0) {
      problems.push(`drawer layout shift ${JSON.stringify(shift)}`);
    }
    if (problems.length) summary.failures.push({ route: record.route, viewport: record.viewport, theme: record.theme, problems });
  }
  return summary;
}

console.log(`\n${PHASE}: ${results.length} captures · ${results.reduce((n, r) => n + (r.summary?.failures?.length ?? 0), 0)} failures`);
const summary = summarize(results);
console.log(`failures: ${summary.failures.length}`);
for (const failure of summary.failures.slice(0, 12)) console.log(' -', JSON.stringify(failure));

await browser.close();
server.close();

/* Copy the audit to the owner's downloads folder so it opens without the repo. */
const downloads = '/workspace/downloads/research-hub-hf02';
if (existsSync('/workspace/downloads')) {
  mkdirSync(path.join(downloads, PHASE), { recursive: true });
  for (const record of results) {
    if (!record.shot) continue;
    const source = path.resolve(record.shot);
    if (existsSync(source)) copyFileSync(source, path.join(downloads, PHASE, path.basename(source)));
  }
  writeFileSync(path.join(downloads, PHASE, 'occupancy.json'), readFileSync(JSON_OUT));
  console.log(`copied ${PHASE} evidence to ${downloads}/${PHASE}`);
}
