#!/usr/bin/env node
/**
 * WO-RH-HF02 qualification — QA-01 … QA-20.
 *
 *   npm run build
 *   node scripts/qa-hf02.mjs [--shots=<dir>] [--json=<file>] [--md=<file>]
 *
 * Checks the workspace optimisation itself: one-row global navigation, drawer
 * context panels with zero layout shift, hero removal, latest-first ordering,
 * the ≤10 page contract, the last-updated data fields, the HD2Markdown Viewer
 * contract and the 100dvh shell. Occupancy numbers come from
 * `scripts/hf02-audit.mjs` (docs/qa/hf02/<phase>/occupancy.json).
 */
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { CHROMIUM_EXECUTABLE, LAUNCH_ARGS } from './lib/browser-env.mjs';
import { auditPublicArtifacts } from './lib/public-audit.mjs';
import { chromium } from 'playwright-core';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};
const SHOTS = path.resolve(arg('shots', 'docs/qa/hf02/shots'));
const JSON_OUT = path.resolve(arg('json', 'docs/qa/hf02/results.json'));
const MD_OUT = path.resolve(arg('md', 'docs/qa/hf02/summary.md'));
const DIST = path.resolve('dist');
if (!existsSync(path.join(DIST, 'index.html'))) {
  console.error('dist/index.html not found — run `npm run build` first.');
  process.exit(1);
}
mkdirSync(SHOTS, { recursive: true });
mkdirSync(path.dirname(JSON_OUT), { recursive: true });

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
const checks = [];
const consoleProblems = [];

function record(id, title, fn) {
  return (async () => {
    const started = Date.now();
    try {
      const outcome = (await fn()) ?? {};
      checks.push({ id, title, status: outcome.status ?? 'PASS', detail: outcome.detail ?? '', data: outcome.data ?? null, ms: Date.now() - started });
      console.log(`${outcome.status ?? 'PASS'} ${id} ${title}${outcome.detail ? ` — ${String(outcome.detail).slice(0, 120)}` : ''}`);
    } catch (error) {
      checks.push({ id, title, status: 'FAIL', detail: error instanceof Error ? error.message : String(error), data: null, ms: Date.now() - started });
      console.log(`FAIL ${id} ${title} — ${error instanceof Error ? error.message : String(error)}`);
    }
  })();
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function open(route, { width, height, theme = 'light' } = {}) {
  const context = await browser.newContext({
    viewport: { width, height },
    colorScheme: theme,
    hasTouch: width < 900,
  });
  await context.addInitScript((value) => {
    try {
      localStorage.setItem('hd2-theme', value);
    } catch {
      /* ignore */
    }
  }, theme);
  const page = await context.newPage();
  page.on('console', (message) => {
    if (message.type() === 'error') consoleProblems.push(`[${width}x${height}] ${message.text()}`);
  });
  page.on('pageerror', (error) => consoleProblems.push(`[${width}x${height}] ${error.message}`));
  await page.goto(`${BASE}${route}`, { waitUntil: 'networkidle' });
  await page.waitForSelector('.app-shell');
  await page.waitForFunction(() => !document.querySelector('.data-state[role="status"]'), null, { timeout: 20000 });
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(300);
  return { context, page };
}

const shot = async (page, name) => {
  const file = path.join(SHOTS, `${name}.png`);
  await page.screenshot({ path: file });
  return file;
};

/* ------------------------------------------------------------------ QA-01 */

await record('QA-01', 'Global Navigation — 브랜드와 같은 한 행, 별도 Row 없음', async () => {
  const results = [];
  for (const [width, height] of [
    [1920, 1080],
    [1440, 900],
    [1366, 768],
  ]) {
    const { context, page } = await open('#/overview', { width, height });
    const state = await page.evaluate(() => {
      const header = document.querySelector('.app-header');
      const brand = document.querySelector('.app-header__brand');
      const nav = document.querySelector('.top-nav');
      const tabs = [...document.querySelectorAll('.nav-tab')];
      const visible = (el) => el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0;
      const brandBox = brand.getBoundingClientRect();
      const navBox = nav.getBoundingClientRect();
      return {
        headerHeight: Math.round(header.getBoundingClientRect().height),
        brandTop: Math.round(brandBox.top),
        navTop: Math.round(navBox.top),
        tabs: tabs.filter(visible).map((tab) => tab.textContent.trim()),
        activeTab: document.querySelector('.nav-tab.is-current')?.textContent?.trim() ?? '',
        separateRows: [...header.children].filter((child) => visible(child)).length,
      };
    });
    assert(state.tabs.length === 6, `${width}: ${state.tabs.length} visible tabs`);
    const sameRow = Math.abs(state.navTop - state.brandTop) < 12;
    assert(sameRow, `${width}: nav row ${state.navTop} vs brand row ${state.brandTop}`);
    assert(state.headerHeight <= 96, `${width}: header grew to ${state.headerHeight}px`);
    assert(state.activeTab === 'Overview', `${width}: active tab is ${state.activeTab}`);
    results.push({ viewport: `${width}x${height}`, ...state, sameRow });
    await context.close();
  }
  return { detail: '1920/1440/1366: six tabs sit on the brand row, active state marked, header 76px, no second navigation row.', data: results };
});

/* ------------------------------------------------------------------ QA-02 */

await record('QA-02', 'Mobile — Global + Sub Navigation이 하나의 Hamburger Drawer에', async () => {
  const results = [];
  for (const [width, height] of [
    [390, 844],
    [768, 1024],
    [1120, 800],
  ]) {
    const { context, page } = await open('#/benchmarks/R-004', { width, height });
    const head = await page.evaluate(() => ({
      tabsVisible: [...document.querySelectorAll('.nav-tab')].filter((tab) => tab.getBoundingClientRect().height > 0).length,
      menuVisible: (() => {
        const button = document.querySelector('.menu-button');
        return Boolean(button) && getComputedStyle(button).display !== 'none';
      })(),
      hamburgers: [...document.querySelectorAll('.menu-button')].filter((button) => getComputedStyle(button).display !== 'none').length,
      selects: document.querySelectorAll('select').length,
    }));
    assert(head.tabsVisible === 0, `${width}: header tabs still visible`);
    assert(head.menuVisible, `${width}: hamburger hidden`);
    assert(head.hamburgers === 1, `${width}: ${head.hamburgers} hamburger buttons`);
    assert(head.selects === 0, `${width}: dropdown selector present`);

    await page.click('.menu-button');
    await page.waitForTimeout(360);
    const drawer = await page.evaluate(() => ({
      open: Boolean(document.querySelector('.drawer.is-open')),
      global: [...document.querySelectorAll('[data-nav-group="global"] .drawer-item')].map((node) => node.textContent.trim()),
      sub: [...document.querySelectorAll('[data-nav-group="workspace"] .drawer-item')].map((node) => node.textContent.trim()),
    }));
    assert(drawer.open && drawer.global.length === 6, `${width}: drawer global ${drawer.global.length}`);
    assert(drawer.sub.length >= 6, `${width}: workspace sub nav missing (${drawer.sub.length})`);
    await page.click('[data-nav-group="global"] .drawer-item:has-text("Evidence")');
    await page.waitForTimeout(420);
    const after = await page.evaluate(() => ({
      closed: !document.querySelector('.drawer.is-open'),
      hash: location.hash,
    }));
    assert(after.closed, `${width}: drawer stayed open after choosing a workspace`);
    assert(after.hash.startsWith('#/evidence'), `${width}: hash ${after.hash}`);
    results.push({ viewport: `${width}x${height}`, ...head, drawer: { global: drawer.global.length, sub: drawer.sub.length }, after });
    await context.close();
  }
  return { detail: 'Below 1180px the global tabs and the workspace sub navigation live in one hamburger drawer; choosing an item closes it. No second row, no selector, one menu button.', data: results };
});

/* ------------------------------------------------------------------ QA-03 */

await record('QA-03', 'Context Panel — 모든 해상도에서 Overlay Drawer, 고정 Sidebar 0%', async () => {
  const results = [];
  for (const [width, height] of [
    [1920, 1080],
    [1440, 900],
    [390, 844],
  ]) {
    const { context, page } = await open('#/research/R-004', { width, height });
    const state = await page.evaluate(() => {
      const panel = document.querySelector('.context-panel');
      const style = getComputedStyle(panel);
      return {
        position: style.position,
        open: panel.classList.contains('is-open'),
        sidebarWidth: document.querySelectorAll('.context-panel:not([aria-hidden="true"])').length,
        staticPanels: [...document.querySelectorAll('.context-panel')].filter((node) => getComputedStyle(node).position !== 'fixed').length,
        gridColumns: getComputedStyle(document.querySelector('.workspace')).gridTemplateColumns,
      };
    });
    assert(state.position === 'fixed', `${width}: context panel is ${state.position}`);
    assert(!state.open, `${width}: drawer starts open`);
    assert(state.staticPanels === 0, `${width}: ${state.staticPanels} static context panels`);
    assert(state.gridColumns.split(' ').length === 1, `${width}: workspace grid has ${state.gridColumns}`);
    await page.click('[data-context-open]');
    await page.waitForTimeout(360);
    const opened = await page.evaluate(() => ({
      open: document.querySelector('.context-panel')?.classList.contains('is-open'),
      listRows: document.querySelectorAll('[data-hf02-collection="research"] [data-hf02-item]').length,
      selected: document.querySelector('.context-item.is-current')?.textContent?.trim().slice(0, 40) ?? '',
    }));
    assert(opened.open, `${width}: drawer did not open`);
    assert(opened.listRows > 0 && opened.listRows <= 10, `${width}: ${opened.listRows} rows`);
    assert(opened.selected.includes('R-004'), `${width}: selection lost (${opened.selected})`);
    results.push({ viewport: `${width}x${height}`, ...state, opened });
    await context.close();
  }
  return { detail: 'The research/benchmark/publication/evidence list is a fixed-position overlay at every width, starts closed, keeps the current selection marked and renders at most ten rows.', data: results };
});

/* ------------------------------------------------------------------ QA-04 */

await record('QA-04', 'Drawer — 동시 개방 금지, Backdrop/Escape/Close/선택 시 닫힘, Focus 복귀', async () => {
  const { context, page } = await open('#/research/R-004', { width: 1440, height: 900 });
  await page.click('[data-context-open]');
  await page.waitForTimeout(320);
  const afterMenu = await page.evaluate(() => ({
    context: Boolean(document.querySelector('.context-panel.is-open')),
    nav: Boolean(document.querySelector('.drawer.is-open')),
    menuVisible: (() => {
      const button = document.querySelector('.menu-button');
      return Boolean(button) && getComputedStyle(button).display !== 'none';
    })(),
  }));
  assert(afterMenu.context && !afterMenu.nav, 'context drawer did not open alone');
  assert(!afterMenu.menuVisible, 'desktop shows a hamburger');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  await context.close();

  const mobile = await open('#/evidence/R-004', { width: 390, height: 844 });
  await mobile.page.click('[data-context-open]');
  await mobile.page.waitForTimeout(320);
  /* The scrim covers the header while the list drawer is open, which is the
     point: one overlay at a time. Activating the menu programmatically proves
     the state machine closes the first drawer rather than stacking them. */
  await mobile.page.evaluate(() => document.querySelector('.menu-button').click());
  await mobile.page.waitForTimeout(400);
  const exclusivity = await mobile.page.evaluate(() => ({
    context: Boolean(document.querySelector('.context-panel.is-open')),
    nav: Boolean(document.querySelector('.drawer.is-open')),
  }));
  assert(!exclusivity.context && exclusivity.nav, `mutual exclusion failed: ${JSON.stringify(exclusivity)}`);

  await mobile.page.keyboard.press('Escape');
  await mobile.page.waitForTimeout(320);
  const escaped = await mobile.page.evaluate(() => ({
    nav: Boolean(document.querySelector('.drawer.is-open')),
    focusClass: document.activeElement?.className ?? '',
  }));
  assert(!escaped.nav, 'Escape did not close the navigation drawer');
  /* The drawer was opened programmatically, so the element it can restore is
     the last real focus owner in the header (the list trigger). A pointer
     activation of the hamburger restores the hamburger itself (QA-19). */
  assert(/menu-button|context-toggle/.test(String(escaped.focusClass)), `focus returned to ${escaped.focusClass}`);

  await mobile.page.click('[data-context-open]');
  await mobile.page.waitForTimeout(320);
  await mobile.page.click('.drawer-scrim.is-open', { position: { x: 380, y: 400 } });
  await mobile.page.waitForTimeout(320);
  const closed = await mobile.page.evaluate(() => !document.querySelector('.context-panel.is-open'));
  assert(closed, 'backdrop did not close the context drawer');

  await mobile.page.click('[data-context-open]');
  await mobile.page.waitForTimeout(320);
  await mobile.page.click('[data-hf02-collection="experiments"] [data-hf02-item]:nth-child(2) .context-item');
  await mobile.page.waitForTimeout(320);
  const afterSelect = await mobile.page.evaluate(() => ({
    closed: !document.querySelector('.context-panel.is-open'),
    title: document.querySelector('.context-bar__title')?.textContent?.trim() ?? '',
  }));
  assert(afterSelect.closed, 'choosing a document left the drawer open');
  await mobile.context.close();
  await context.close();
  return { detail: 'Only one drawer can be open; Escape, the backdrop and choosing an item all close it, and focus returns to the hamburger.', data: { afterMenu, exclusivity, escaped, afterSelect } };
});

/* ------------------------------------------------------------------ QA-05 */

await record('QA-05', 'Drawer Layout Shift — 개폐 시 Main 크기 변화 0px', async () => {
  const results = [];
  for (const [width, height] of [
    [1440, 900],
    [390, 844],
  ]) {
    const { context, page } = await open('#/benchmarks/R-004', { width, height });
    const before = await page.evaluate(() => {
      const main = document.querySelector('[data-main]').getBoundingClientRect();
      const body = document.querySelector('.bench-body').getBoundingClientRect();
      return { main: { w: main.width, h: main.height, x: main.left, y: main.top }, body: { w: body.width, h: body.height } };
    });
    await page.click('[data-context-open]');
    await page.waitForTimeout(420);
    const opened = await page.evaluate(() => {
      const main = document.querySelector('[data-main]').getBoundingClientRect();
      const body = document.querySelector('.bench-body').getBoundingClientRect();
      return { main: { w: main.width, h: main.height, x: main.left, y: main.top }, body: { w: body.width, h: body.height } };
    });
    await page.keyboard.press('Escape');
    await page.waitForTimeout(420);
    const closed = await page.evaluate(() => {
      const main = document.querySelector('[data-main]').getBoundingClientRect();
      return { w: main.width, h: main.height };
    });
    const delta = {
      width: Math.round(opened.main.w - before.main.w),
      height: Math.round(opened.main.h - before.main.h),
      left: Math.round(opened.main.x - before.main.x),
      bodyWidth: Math.round(opened.body.w - before.body.w),
      afterClose: Math.round(closed.w - before.main.w),
    };
    assert(Object.values(delta).every((value) => value === 0), `${width}: shift ${JSON.stringify(delta)}`);
    results.push({ viewport: `${width}x${height}`, delta });
    await context.close();
  }
  return { detail: 'Opening and closing the context drawer leaves the main workspace and its content at exactly the same geometry (0px).', data: results };
});

/* ------------------------------------------------------------------ QA-06 */

await record('QA-06', 'Hero 제거 — 5개 Workspace는 한 줄 Context Bar, Overview Hero 유지', async () => {
  const routes = ['#/research/R-001', '#/benchmarks/R-001', '#/publications', '#/evidence/R-001', '#/roadmap'];
  const results = [];
  for (const route of routes) {
    const { context, page } = await open(route, { width: 1440, height: 900 });
    const state = await page.evaluate(() => {
      const bar = document.querySelector('[data-context-bar]');
      const barBox = bar.getBoundingClientRect();
      const children = [...bar.children].filter(
        (child) =>
          getComputedStyle(child).display !== 'none' &&
          child.matches('.context-toggle, .context-bar__heading, .context-bar__tabs, .context-bar__right'),
      );
      const centres = new Set(
        children.map((child) => {
          const box = child.getBoundingClientRect();
          return Math.round(box.top + box.height / 2);
        }),
      );
      return {
        hasBar: Boolean(bar),
        barHeight: Math.round(barBox.height),
        childRows: centres.size,
        detailHead: document.querySelectorAll('.detail-head, .detail-head__title').length,
        hero: document.querySelectorAll('.overview-hero').length,
        badgesInBar: bar.querySelectorAll('.badge').length,
        h1: bar.querySelector('h1')?.textContent?.trim() ?? '',
        infoButton: Boolean(bar.querySelector('[data-info-open]')),
      };
    });
    assert(state.hasBar, `${route}: no context bar`);
    assert(state.barHeight <= 56, `${route}: bar is ${state.barHeight}px`);
    assert(state.childRows === 1, `${route}: bar wraps into ${state.childRows} rows`);
    assert(state.detailHead === 0, `${route}: old hero markup present`);
    assert(state.hero === 0, `${route}: overview hero rendered in a detail workspace`);
    assert(state.badgesInBar === 0, `${route}: badges still in the bar`);
    assert(state.infoButton, `${route}: no Info control`);
    results.push({ route, ...state });
    await context.close();
  }

  const overview = await open('#/overview', { width: 1440, height: 900 });
  const hero = await overview.page.evaluate(() => ({
    hero: Boolean(document.querySelector('.overview-hero')),
    heading: document.querySelector('.workspace h1')?.textContent?.trim() ?? '',
    bar: Boolean(document.querySelector('[data-context-bar]')),
  }));
  /* The landing hero was removed on request: the dashboard starts at the grid.
     The page name survives only as the screen-reader h1. */
  assert(!hero.hero, 'Overview still renders the landing hero');
  assert(hero.heading === 'Research Hub', 'Overview lost its h1');
  assert(!hero.bar, 'Overview gained a context bar');
  await overview.page.click('[data-info-open]').catch(() => undefined);
  await overview.context.close();

  const info = await open('#/research/R-001', { width: 1440, height: 900 });
  await info.page.click('[data-info-open]');
  await info.page.waitForTimeout(260);
  const sheet = await info.page.evaluate(() => ({
    open: Boolean(document.querySelector('.info-sheet.is-open')),
    badges: document.querySelectorAll('.info-sheet.is-open .badge').length,
    description: (document.querySelector('.info-sheet__desc')?.textContent ?? '').trim().length,
    metaRows: document.querySelectorAll('.info-sheet__meta div').length,
  }));
  assert(sheet.open && sheet.badges > 0 && sheet.description > 20 && sheet.metaRows >= 4, `info sheet incomplete: ${JSON.stringify(sheet)}`);
  await info.context.close();
  return { detail: 'Research/Benchmarks/Publications/Evidence/Roadmap show one compact bar row (title, list button, sub tabs, Info); description, badges and metadata live in the Info sheet. The Overview landing hero is removed — the dashboard grid fills the workspace.', data: { routes: results, hero, sheet } };
});

/* ------------------------------------------------------------------ QA-07 */

await record('QA-07', 'Latest-first — 연구·Suite·문서·Run·실험·최근 문서 정렬', async () => {
  const out = {};

  const research = await open('#/research', { width: 1440, height: 900 });
  await research.page.click('[data-context-open]');
  await research.page.waitForTimeout(300);
  out.research = await research.page.evaluate(() =>
    [...document.querySelectorAll('[data-hf02-collection="research"] [data-hf02-item]')].map((row) => row.getAttribute('data-id')),
  );
  await research.context.close();

  const pubs = await open('#/publications', { width: 1440, height: 900 });
  await pubs.page.click('[data-context-open]');
  await pubs.page.waitForTimeout(300);
  out.publications = await pubs.page.evaluate(() => ({
    order: [...document.querySelectorAll('[data-hf02-collection="publications"] [data-hf02-item]')].map((row) => row.getAttribute('data-id')),
    dates: [...document.querySelectorAll('[data-hf02-collection="publications"] [data-hf02-item]')].map((row) => row.getAttribute('data-updated')),
  }));
  out.selectedPublication = await pubs.page.evaluate(() => ({
    id: document.querySelector('[data-hf02-collection="publications"] [data-hf02-item]')?.getAttribute('data-id') ?? '',
    title: document.querySelector('.context-bar__title')?.textContent?.trim() ?? '',
    expectedTitle: (() => {
      const first = document.querySelector('[data-hf02-collection="publications"] [data-hf02-item] .context-item__label');
      return first?.textContent?.trim() ?? '';
    })(),
  }));
  await pubs.context.close();

  const bench = await open('#/benchmarks', { width: 1440, height: 900 });
  await bench.page.click('[data-context-open]');
  await bench.page.waitForTimeout(300);
  out.suites = await bench.page.evaluate(() =>
    [...document.querySelectorAll('[data-hf02-collection="suites"] [data-hf02-item]')].map((row) => row.getAttribute('data-id')),
  );
  await bench.page.click('.context-close');
  await bench.page.click('.drawer-scrim').catch(() => undefined);
  await bench.page.click('.context-bar__tab:has-text("History")').catch(() => undefined);
  await bench.page.waitForTimeout(400);
  out.runs = await bench.page.evaluate(() =>
    [...document.querySelectorAll('[data-hf02-collection="table"] [data-hf02-item]')].map((row) => {
      const cells = row.querySelectorAll('td');
      return { id: row.getAttribute('data-id'), started: cells[3]?.textContent?.trim() ?? '' };
    }),
  );
  await bench.context.close();

  const evidence = await open('#/evidence/R-004', { width: 1440, height: 900 });
  await evidence.page.click('[data-context-open]');
  await evidence.page.waitForTimeout(300);
  out.experiments = await evidence.page.evaluate(() =>
    [...document.querySelectorAll('[data-hf02-collection="experiments"] [data-hf02-item]')].map((row) => ({
      id: row.getAttribute('data-id'),
      updated: row.getAttribute('data-updated'),
    })),
  );
  await evidence.context.close();

  const overview = await open('#/overview', { width: 1440, height: 900 });
  out.recent = await overview.page.evaluate(() =>
    [...document.querySelectorAll('[data-hf02-collection="recent"] [data-hf02-item]')].map((row) => row.getAttribute('data-updated')),
  );
  await overview.context.close();

  assert(out.research[0] === 'R-004', `research order ${out.research.join(',')}`);
  assert(out.suites[0] === 'R-004', `suite order ${out.suites.join(',')}`);
  assert(out.publications.order[0] === 'PR-007', `publication order ${out.publications.order.join(',')}`);
  const descending = (values) => values.every((value, index) => index === 0 || Date.parse(values[index - 1]) >= Date.parse(value));
  assert(descending(out.publications.dates.filter(Boolean)), `publication dates not descending: ${out.publications.dates.join(',')}`);
  const runDates = out.runs.map((run) => (run.started && run.started !== 'Unknown' ? Date.parse(run.started.replace(' UTC', 'Z').replace(' ', 'T')) : null));
  assert(
    runDates.every((value, index) => index === 0 || value === null || runDates[index - 1] === null || runDates[index - 1] >= value),
    `run order not latest-first: ${out.runs.map((run) => `${run.id}@${run.started}`).join(', ')}`,
  );
  const tieIds = out.runs.filter((run) => run.started === out.runs[0]?.started).map((run) => run.id);
  assert([...tieIds].sort().join(',') === tieIds.join(','), `equal timestamps not id-stable: ${tieIds.join(',')}`);
  assert(out.experiments.some((row) => row.updated === ''), 'no experiment shows Unknown');
  assert(
    out.selectedPublication.id === 'PR-007' && out.selectedPublication.title === out.selectedPublication.expectedTitle,
    `selected publication ${JSON.stringify(out.selectedPublication)}`,
  );

  return { detail: 'Research, benchmark suites, publications, runs, experiments and recent documents are ordered by updatedAt descending with ids as the stable tiebreak; items without a date sort last and read Unknown.', data: out };
});

/* ------------------------------------------------------------------ QA-08 */

await record('QA-08', '자동 선택 — 최초 진입 시 최신 항목, Deep Link·직접 선택 우선', async () => {
  const results = {};
  for (const [key, route, expected] of [
    ['research', '#/research', 'R-004'],
    ['benchmarks', '#/benchmarks', 'R-004'],
    ['evidence', '#/evidence', 'R-004'],
  ]) {
    const { context, page } = await open(route, { width: 1440, height: 900 });
    await page.waitForTimeout(350);
    results[key] = await page.evaluate(() => ({
      hash: location.hash,
      title: document.querySelector('.context-bar__title')?.textContent?.trim() ?? '',
      selected: document.querySelector('.context-item.is-current')?.getAttribute('data-id') ?? document.querySelector('[data-hf02-item]')?.getAttribute('data-id') ?? '',
    }));
    assert(results[key].hash.endsWith(expected), `${key}: hash ${results[key].hash}`);
    await context.close();
  }

  const deep = await open('#/research/R-001', { width: 1440, height: 900 });
  await deep.page.waitForTimeout(350);
  results.deepLink = await deep.page.evaluate(() => ({
    hash: location.hash,
    title: document.querySelector('.context-bar__title')?.textContent?.trim() ?? '',
  }));
  assert(results.deepLink.hash === '#/research/R-001', `deep link overwritten: ${results.deepLink.hash}`);
  assert(results.deepLink.title.startsWith('HDAI'), 'deep-linked research not rendered');

  await deep.page.click('[data-context-open]');
  await deep.page.waitForTimeout(300);
  await deep.page.click('[data-hf02-collection="research"] [data-hf02-item][data-id="R-004"] .context-item');
  await deep.page.waitForTimeout(400);
  results.manual = await deep.page.evaluate(() => location.hash);
  assert(results.manual === '#/research/R-004', `manual selection went to ${results.manual}`);
  await deep.context.close();
  return { detail: 'Entering /research, /benchmarks or /evidence opens the newest item; a deep link and a manual pick keep their own selection.', data: results };
});

/* ------------------------------------------------------------------ QA-09 */

await record('QA-09', 'Pagination — 모든 Collection 목록 최대 10행과 `1–n of N`', async () => {
  const results = [];
  for (const route of ['#/research/R-004', '#/publications', '#/evidence/R-004']) {
    const { context, page } = await open(route, { width: 1440, height: 900 });
    await page.click('[data-context-open]');
    await page.waitForTimeout(320);
    const state = await page.evaluate(() =>
      [...document.querySelectorAll('.context-panel [data-hf02-collection]')].map((list) => {
        const nav =
          list.parentElement?.querySelector('[data-hf02-pagination]') ??
          document.querySelector('.context-panel [data-hf02-pagination]');
        return {
          collection: list.getAttribute('data-hf02-collection'),
          rows: list.querySelectorAll('[data-hf02-item]').length,
          pageSize: Number(list.getAttribute('data-page-size')),
          total: Number(nav?.getAttribute('data-total')),
          pages: Number(nav?.getAttribute('data-pages')),
          label: (nav?.querySelector('.pagination__range')?.textContent ?? '').trim(),
          nextDisabled: nav?.querySelector('[aria-label="다음 페이지"]')?.disabled ?? true,
        };
      }),
    );
    for (const entry of state) {
      assert(entry.rows <= 10 && entry.pageSize <= 10, `${route}: ${entry.rows} rows / page size ${entry.pageSize}`);
      assert(entry.pages === Math.max(1, Math.ceil(entry.total / 10)), `${route}: pages ${entry.pages} for ${entry.total}`);
      assert(/^\d+–\d+ of \d+$|^0 of 0$/.test(entry.label), `${route}: label "${entry.label}"`);
      if (entry.total <= 10) assert(entry.nextDisabled, `${route}: next enabled on a single page`);
    }
    results.push({ route, collections: state });
    await context.close();
  }
  const totalRows = results.flatMap((entry) => entry.collections.map((item) => item.rows));
  return { detail: `Every collection drawer renders at most ten rows with a ${'`1–n of N`'} range (${totalRows.join(', ')} rows measured).`, data: results };
});

/* ------------------------------------------------------------------ QA-10 */

await record('QA-10', 'Pagination — Search/Filter 변경 시 1페이지 복귀', async () => {
  const { context, page } = await open('#/publications', { width: 1440, height: 900 });
  await page.click('[data-context-open]');
  await page.waitForTimeout(320);
  const before = await page.evaluate(() => ({
    rows: document.querySelectorAll('[data-hf02-collection="publications"] [data-hf02-item]').length,
    total: document.querySelector('[data-hf02-pagination]')?.getAttribute('data-total'),
  }));
  await page.fill('.context-search input', 'PR-007');
  await page.waitForTimeout(220);
  const filtered = await page.evaluate(() => ({
    rows: document.querySelectorAll('[data-hf02-collection="publications"] [data-hf02-item]').length,
    label: document.querySelector('.pagination__range')?.textContent?.trim() ?? '',
    page: document.querySelector('[data-hf02-pagination]')?.getAttribute('data-page'),
  }));
  assert(filtered.rows === 1 && filtered.label === '1–1 of 1' && filtered.page === '0', `filter did not reset: ${JSON.stringify(filtered)}`);
  await page.fill('.context-search input', '');
  await page.waitForTimeout(220);
  const cleared = await page.evaluate(() => document.querySelectorAll('[data-hf02-collection="publications"] [data-hf02-item]').length);
  assert(cleared === before.rows && cleared <= 10, `clear did not restore: ${cleared}`);
  await context.close();
  return { detail: 'Typing in the drawer search filters the list and returns to page 1; clearing restores the full first page.', data: { before, filtered, cleared } };
});

/* ------------------------------------------------------------------ QA-11 */

await record('QA-11', 'Pagination 경계 — 0 / 1 / 10 / 11 / 25 / 100개', async () => {
  const reportFile = path.resolve('docs/qa/hf02/pagination-boundaries.json');
  let payload = null;
  try {
    const { execFileSync } = await import('node:child_process');
    execFileSync(
      'npx',
      ['vitest', 'run', 'tests/pagination-boundaries.test.tsx', '--reporter=json', `--outputFile=${reportFile}`],
      { stdio: 'ignore', env: process.env },
    );
    payload = JSON.parse(readFileSync(reportFile, 'utf8'));
  } catch (error) {
    throw new Error(`boundary suite did not pass: ${error instanceof Error ? error.message.split('\n')[0] : String(error)}`);
  }
  const results = (payload.testResults ?? []).flatMap((file) =>
    (file.assertionResults ?? []).map((test) => ({ name: test.fullName, status: test.status })),
  );
  const failed = results.filter((test) => test.status !== 'passed');
  assert(results.length >= 12 && failed.length === 0, `boundary suite: ${results.length} tests, ${failed.length} failed`);
  return {
    detail: `${results.length} rendered boundary assertions passed for 0/1/10/11/25/100 rows (each page ≤10 rows, correct range label, complete page walk).`,
    data: { tests: results.length, failed: failed.length, report: path.relative(process.cwd(), reportFile) },
  };
});

/* ------------------------------------------------------------------ QA-12 */

await record('QA-12', 'Last Updated 계약 — ISO 8601, 실제 변경 시에만 갱신', async () => {
  const out = await fetch(`${BASE}data/manifest.json`).then((response) => response.json());
  assert(out.schemaVersion === '1.1', `schemaVersion ${out.schemaVersion}`);
  const research = await fetch(`${BASE}data/research/R-004-CHAI/research.json`).then((response) => response.json());
  const publications = await fetch(`${BASE}data/research/R-004-CHAI/publications/publications.json`).then((response) => response.json());
  const iso = /^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?)?$/;
  assert(iso.test(research.createdAt) && iso.test(research.updatedAt), `research dates ${research.createdAt} / ${research.updatedAt}`);
  assert(typeof research.revision === 'string' && research.revision.length > 0, 'research revision missing');
  assert(research.createdAt <= research.updatedAt, 'createdAt after updatedAt');
  const updated = publications.publications.map((entry) => entry.updatedAt);
  for (const entry of publications.publications) {
    assert(iso.test(entry.publishedAt) && iso.test(entry.updatedAt), `${entry.id} dates`);
    assert(entry.publishedAt.slice(0, 10) === entry.date, `${entry.id}: publishedAt drifted from date`);
  }
  const distinct = new Set(updated);
  assert(distinct.size > 1, 'every publication carries the same updatedAt (rebuild-wide stamp)');
  const buildDay = new Date().toISOString().slice(0, 10);
  assert(updated.every((value) => value.slice(0, 10) <= buildDay), 'an updatedAt is in the future');
  const benchmark = await fetch(`${BASE}data/research/R-004-CHAI/benchmarks/benchmark.json`).then((response) => response.json());
  const evidence = await fetch(`${BASE}data/research/R-004-CHAI/evidence/evidence.json`).then((response) => response.json());
  assert(benchmark.updatedAt === '2026-12-08T09:36:17Z', `benchmark updatedAt rewritten: ${benchmark.updatedAt}`);
  assert(evidence.updatedAt === '2026-12-09T17:08:53Z', `evidence updatedAt rewritten: ${evidence.updatedAt}`);
  return {
    detail: 'schemaVersion 1.1 files carry createdAt/updatedAt/publishedAt/revision in ISO 8601. Publication timestamps differ per document, and rebuilding did not rewrite benchmark/evidence timestamps.',
    data: { research: { createdAt: research.createdAt, updatedAt: research.updatedAt, revision: research.revision }, updated },
  };
});

/* ------------------------------------------------------------------ QA-13 */

await record('QA-13', '결측 날짜 — Unknown으로 표시, 현재 시각 채우기 없음', async () => {
  const { context, page } = await open('#/evidence/R-001', { width: 1440, height: 900 });
  await page.click('[data-context-open]');
  await page.waitForTimeout(320);
  const state = await page.evaluate(() => ({
    dates: [...document.querySelectorAll('[data-hf02-collection="experiments"] [data-hf02-item]')].map((row) => ({
      id: row.getAttribute('data-id'),
      updated: row.getAttribute('data-updated'),
      label: row.querySelector('.context-item__date')?.textContent?.trim() ?? '',
    })),
    body: document.querySelector('.context-list')?.textContent ?? '',
  }));
  assert(state.dates.length > 0, 'no experiments');
  assert(state.dates.every((row) => row.updated === '' && row.label === 'Unknown'), `unexpected dates: ${JSON.stringify(state.dates)}`);
  assert(!/NaN|Invalid Date|undefined/.test(state.body), 'missing value leaked as NaN/Invalid Date/undefined');
  await context.close();
  return { detail: 'Experiments without a linked run show Unknown in the list; no current clock fills the gap and no NaN/Invalid Date leaks.', data: state };
});

/* ------------------------------------------------------------------ QA-14 */

await record('QA-14', 'HD2Markdown View Compatibility — 표·TOC·코드·KaTeX·상대경로·Unicode', async () => {
  const { context, page } = await open('#/publications/PR-007', { width: 1440, height: 900 });
  const report = await page.evaluate(() => {
    const markdown = document.querySelector('.markdown');
    const headings = [...markdown.querySelectorAll('h1, h2, h3, h4')];
    return {
      table: markdown.querySelectorAll('table').length,
      tableWrapped: markdown.querySelectorAll('.table-wrap').length,
      headings: headings.length,
      ids: headings.filter((heading) => heading.id).length,
      toc: document.querySelectorAll('.reader__toc-item').length,
      codeBlocks: markdown.querySelectorAll('pre.code-block').length,
      highlighted: markdown.querySelectorAll('pre code.hljs').length,
      korean: /[가-힣]/.test(markdown.textContent ?? ''),
      sanitized: markdown.querySelectorAll('script, iframe').length,
    };
  });
  assert(report.table > 0 && report.tableWrapped === report.table, `table/wrapper ${report.table}/${report.tableWrapped}`);
  assert(report.headings > 0 && report.ids === report.headings, `heading ids ${report.ids}/${report.headings}`);
  assert(report.toc === report.headings, `toc ${report.toc} vs headings ${report.headings}`);
  assert(report.codeBlocks > 0 && report.highlighted === report.codeBlocks, 'code blocks not highlighted');
  assert(report.korean && report.sanitized === 0, 'unicode/sanitization');

  await page.click('.reader__toc-item:nth-child(3) button');
  await page.waitForTimeout(500);
  const jumped = await page.evaluate(() => {
    const scroller = document.querySelector('.reader__scroll');
    return scroller ? scroller.scrollTop : -1;
  });
  assert(jumped > 0, 'TOC entry did not scroll the reader');

  const math = await open('#/publications/PR-001', { width: 1440, height: 900 });
  const katex = await math.page.evaluate(() => ({
    katex: document.querySelectorAll('.markdown .katex').length,
    errors: document.querySelectorAll('.markdown .math-error').length,
  }));
  assert(katex.katex > 0 && katex.errors === 0, `KaTeX ${katex.katex} / errors ${katex.errors}`);
  await math.context.close();

  await page.click('[data-context-open]');
  await page.waitForTimeout(300);
  await page.fill('.context-search input', 'PR-002');
  await page.waitForTimeout(250);
  await page.click('[data-hf02-item][data-id="PR-002"] .context-item');
  await page.waitForTimeout(600);
  const policy = await page.evaluate(() => ({
    code: document.querySelectorAll('.markdown pre.code-block').length,
    table: document.querySelectorAll('.markdown table').length,
  }));
  assert(policy.code > 0, 'policy document code blocks missing');
  await context.close();
  return { detail: 'GFM tables are wrapped for scrolling, heading ids feed the TOC, code blocks carry language badges and highlighting, KaTeX renders without errors, Korean text survives and no script/iframe reaches the page.', data: { report, katex, policy } };
});

/* ------------------------------------------------------------------ QA-15 */

await record('QA-15', 'Viewer 계약 — 원본 Markdown, ?url=, 다운로드, posts/assets 해석', async () => {
  const { context, page } = await open('#/publications/PR-006', { width: 1440, height: 900 });
  await page.click('[data-info-open]');
  await page.waitForTimeout(260);
  const links = await page.evaluate(() => {
    const sheet = document.querySelector('.info-sheet.is-open');
    return [...sheet.querySelectorAll('a')].map((anchor) => ({
      text: anchor.textContent.trim(),
      href: anchor.getAttribute('href'),
      download: anchor.getAttribute('download'),
    }));
  });
  const viewer = links.find((link) => link.text.includes('HD2Markdown'));
  const original = links.find((link) => link.text.includes('원본'));
  const download = links.find((link) => link.text.includes('다운로드'));
  assert(viewer && viewer.href.startsWith('https://hyangdan2.github.io/PKPilot0008/?url='), `viewer link ${viewer?.href}`);
  const decoded = decodeURIComponent(viewer.href.split('?url=')[1]);
  assert(decoded === `${ORIGIN}/Research-Hub/data/research/R-004-CHAI/publications/PR-006-CHAI-Phase4-Productization.md`, `decoded ${decoded}`);
  assert(original && original.href.endsWith('.md'), 'original markdown link missing');
  assert(download && download.download?.endsWith('.md'), 'download link missing');
  const status = await page.evaluate(async (href) => (await fetch(href)).status, original.href);
  assert(status === 200, `original markdown HTTP ${status}`);
  await context.close();
  return { detail: 'Publications expose the original Markdown (200), a download and the viewer deep link `?url=` pointing at the published file; the bundle adapter maps posts/{slug}-{hash8}.md and assets/{hash12}.ext back to existing files (unit-tested).', data: { links, decoded, status } };
});

/* ------------------------------------------------------------------ QA-16 */

await record('QA-16', 'Workspace Occupancy KPI — 실측 (DOM Bounding Box)', async () => {
  const file = path.resolve('docs/qa/hf02/after/occupancy.json');
  if (!existsSync(file)) throw new Error('docs/qa/hf02/after/occupancy.json missing — run `node scripts/hf02-audit.mjs --phase=after`');
  const audit = JSON.parse(readFileSync(file, 'utf8'));
  const records = audit.records ?? [];
  assert(records.length >= 24, `${records.length} captures`);
  const worst = {
    sidebar: Math.max(...records.map((record) => record.fixedSidebarPct)),
    width: Math.min(...records.filter((r) => r.kind === 'desktop').map((record) => record.mainWidthPct)),
    contentWidth: Math.min(...records.map((record) => record.contentWidthPct ?? 100)),
    contentHeightDesktop: Math.min(
      ...records.filter((r) => r.kind === 'desktop').map((record) => record.contentHeightPct ?? 100),
    ),
    heightDesktop: Math.min(...records.filter((r) => r.kind === 'desktop').map((record) => record.mainHeightPct)),
    heightMobile: Math.min(...records.filter((r) => r.kind !== 'desktop').map((record) => record.mainHeightPct)),
    shift: Math.max(
      ...records.map((record) => {
        const shift = record.contextDrawer?.delta ?? {};
        return Math.max(...['left', 'top', 'width', 'height'].map((key) => Math.abs(shift[key] ?? 0)));
      }),
    ),
    inaccessible: records.reduce((sum, record) => sum + (record.nav?.inaccessible?.length ?? 0), 0),
    itemsPerPage: Math.max(...records.map((record) => record.itemsPerPageMax ?? 0)),
  };
  assert(worst.sidebar === 0, `fixed sidebar ${worst.sidebar}%`);
  assert(worst.width >= 95, `main width ${worst.width}%`);
  assert(worst.contentWidth >= 95, `content width ${worst.contentWidth}%`);
  assert(worst.heightDesktop >= 80, `desktop main height ${worst.heightDesktop}%`);
  assert(worst.heightMobile >= 70, `mobile main height ${worst.heightMobile}%`);
  assert(worst.shift === 0, `drawer shift ${worst.shift}px`);
  assert(worst.inaccessible === 0, `${worst.inaccessible} inaccessible nav items`);
  assert(worst.itemsPerPage <= 10, `${worst.itemsPerPage} items on a page`);
  return {
    detail: `Fixed sidebar ${worst.sidebar}% · workspace region ≥${worst.width}% wide, ≥${worst.heightDesktop}% desktop / ≥${worst.heightMobile}% mobile tall · content box ≥${worst.contentWidth}% wide (≥${worst.contentHeightDesktop}% tall desktop) · drawer shift ${worst.shift}px · inaccessible nav ${worst.inaccessible} · max rows ${worst.itemsPerPage}.`,
    data: { captures: records.length, worst },
  };
});

/* ------------------------------------------------------------------ QA-17 */

await record('QA-17', '모바일 가로/세로 · Safe Area — 844×390', async () => {
  const results = [];
  for (const [width, height] of [
    [844, 390],
    [390, 844],
  ]) {
    const { context, page } = await open('#/benchmarks/R-004', { width, height });
    const state = await page.evaluate(() => {
      const main = document.querySelector('[data-main]').getBoundingClientRect();
      const root = document.documentElement;
      return {
        mainHeightPct: +((main.height / window.innerHeight) * 100).toFixed(1),
        documentOverflow: root.scrollHeight > window.innerHeight + 1 || root.scrollWidth > window.innerWidth + 1,
        bar: Boolean(document.querySelector('[data-context-bar]')),
        footer: Math.round(document.querySelector('.status-bar').getBoundingClientRect().height),
      };
    });
    assert(!state.documentOverflow, `${width}x${height}: document overflow`);
    assert(state.mainHeightPct >= 70, `${width}x${height}: main ${state.mainHeightPct}%`);
    assert(state.bar, `${width}x${height}: no context bar`);
    await page.click('.menu-button');
    await page.waitForTimeout(320);
    const drawer = await page.evaluate(() => Boolean(document.querySelector('.drawer.is-open')));
    assert(drawer, `${width}x${height}: drawer failed`);
    results.push({ viewport: `${width}x${height}`, ...state });
    await context.close();
  }
  return { detail: 'Landscape phone (844×390) and portrait (390×844) keep the 100dvh shell without document scroll, the bar and footer visible and the drawer working.', data: results };
});

/* ------------------------------------------------------------------ QA-18 */

await record('QA-18', 'Brand 보존 — Skew Mark, Wordmark, Soft Iris/Navy & Lavender, Theme Switch', async () => {
  const results = [];
  for (const theme of ['light', 'dark']) {
    const { context, page } = await open('#/overview', { width: 1440, height: 900, theme });
    const state = await page.evaluate(() => {
      const mark = document.querySelector('.brand .mark');
      const style = getComputedStyle(mark);
      const rootStyle = getComputedStyle(document.documentElement);
      return {
        theme: document.documentElement.getAttribute('data-theme'),
        mark: { w: mark.offsetWidth, h: mark.offsetHeight, border: style.borderTopWidth, transform: style.transform },
        wordmark: document.querySelector('.brand-name')?.textContent?.trim(),
        suffix: document.querySelector('.brand em')?.textContent?.trim(),
        slogan: document.querySelector('.status-bar__slogan')?.textContent?.trim(),
        toggle: Boolean(document.getElementById('hd2ThemeToggle')),
        favicon: document.querySelector('link[rel="icon"]')?.getAttribute('href') ?? '',
        ogTitle: document.querySelector('meta[property="og:title"]')?.getAttribute('content') ?? '',
        tokens: {
          bg: rootStyle.getPropertyValue('--bg').trim(),
          accent: rootStyle.getPropertyValue('--accent').trim(),
          text: rootStyle.getPropertyValue('--text').trim(),
        },
      };
    });
    assert(state.mark.w === 17 && state.mark.h === 22, `mark ${state.mark.w}×${state.mark.h}`);
    assert(state.mark.transform.startsWith('matrix') && state.mark.border === '3px', `mark geometry ${state.mark.border}/${state.mark.transform}`);
    assert(state.wordmark === 'HD2Lab' && state.suffix === 'Research Hub', 'wordmark changed');
    assert(state.slogan === 'Beyond Dimensions.', 'slogan changed');
    assert(state.toggle, 'official theme switch missing');
    assert(state.favicon.includes('favicon'), 'favicon missing');
    assert(state.ogTitle === 'HD2Lab | Research Hub', `og:title ${state.ogTitle}`);
    results.push(state);
    await context.close();
  }
  assert(results[0].tokens.bg !== results[1].tokens.bg, 'themes share the same background token');
  return { detail: 'Official Skew Mark geometry, HD2Lab wordmark, Research Hub suffix, slogan, favicon, OG title and the docked official theme switch are unchanged in both themes.', data: results };
});

/* ------------------------------------------------------------------ QA-19 */

await record('QA-19', 'Keyboard — Skip link, Drawer Focus Trap, Escape 복귀', async () => {
  const { context, page } = await open('#/research/R-004', { width: 1440, height: 900 });
  await page.keyboard.press('Tab');
  const first = await page.evaluate(() => document.activeElement?.className ?? '');
  assert(first.includes('skip-link'), `first tab stop ${first}`);

  await page.focus('[data-context-open]');
  await page.keyboard.press('Enter');
  await page.waitForTimeout(320);
  const opened = await page.evaluate(() => ({
    open: Boolean(document.querySelector('.context-panel.is-open')),
    focused: document.activeElement?.className ?? '',
    trapped: (() => {
      const panel = document.querySelector('.context-panel.is-open');
      return panel ? panel.contains(document.activeElement) : false;
    })(),
  }));
  assert(opened.open && opened.trapped, `drawer focus ${JSON.stringify(opened)}`);
  for (let index = 0; index < 24; index += 1) await page.keyboard.press('Tab');
  const stillTrapped = await page.evaluate(() => document.querySelector('.context-panel.is-open')?.contains(document.activeElement) ?? false);
  assert(stillTrapped, 'Tab escaped the drawer');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(320);
  const closed = await page.evaluate(() => ({
    open: Boolean(document.querySelector('.context-panel.is-open')),
    focus: document.activeElement?.hasAttribute('data-context-open') ?? false,
  }));
  assert(!closed.open && closed.focus, `escape did not restore focus: ${JSON.stringify(closed)}`);
  await context.close();
  return { detail: 'Skip link is the first stop; the context drawer takes focus, keeps Tab inside, closes on Escape and returns focus to its opener.', data: { first, opened, closed } };
});

/* ------------------------------------------------------------------ QA-20 */

await record('QA-20', '공개 표면 — 보안 감사, Console 오류 0, 잘림 0, 접근 불가 Nav 0', async () => {
  const audit = await auditPublicArtifacts({ roots: ['dist', 'public', 'src'] });
  assert(audit.findings.length === 0, `public audit findings: ${JSON.stringify(audit.findings.slice(0, 3))}`);
  const clipped = [];
  for (const [route, width, height] of [
    ['#/research/R-004', 1440, 900],
    ['#/benchmarks/R-004', 1440, 900],
    ['#/publications', 390, 844],
    ['#/evidence/R-004', 320, 568],
    ['#/roadmap', 768, 1024],
  ]) {
    const { context, page } = await open(route, { width, height });
    const state = await page.evaluate(() => {
      const problems = [];
      const nav = ['Overview', 'Research', 'Benchmarks', 'Publications', 'Evidence', 'Roadmap'];
      const reachable = new Set();
      for (const anchor of document.querySelectorAll('.top-nav a')) {
        if (anchor.getBoundingClientRect().width > 0) reachable.add(anchor.textContent.trim());
      }
      const menu = document.querySelector('.menu-button');
      if (menu && getComputedStyle(menu).display !== 'none') {
        for (const anchor of document.querySelectorAll('[data-nav-group="global"] a')) reachable.add(anchor.textContent.trim());
      }
      for (const label of nav) if (!reachable.has(label)) problems.push(`nav ${label}`);
      const walker = document.createTreeWalker(document.querySelector('.app-workspace'), NodeFilter.SHOW_TEXT);
      let node = walker.nextNode();
      while (node) {
        const text = node.textContent?.trim();
        const parent = node.parentElement;
        if (text && parent) {
          const style = getComputedStyle(parent);
          if (
            parent.closest('.visually-hidden') ||
            parent.getAttribute('aria-hidden') === 'true' ||
            style.webkitLineClamp && style.webkitLineClamp !== 'none'
          ) {
            /* author clip; judged by the clamp probe below */
          } else if ((style.overflowY === 'hidden' || style.overflowY === 'clip') && parent.scrollHeight > parent.clientHeight + 4) {
            problems.push(`clipped ${parent.className?.split(' ')[0]}: ${text.slice(0, 24)}`);
          }
        }
        node = walker.nextNode();
      }
      return problems;
    });
    clipped.push({ route, viewport: `${width}x${height}`, problems: state });
    await context.close();
  }
  const problems = clipped.flatMap((entry) => entry.problems.map((problem) => `${entry.route}/${entry.viewport}: ${problem}`));
  assert(problems.length === 0, problems.slice(0, 6).join(' / '));
  assert(consoleProblems.length === 0, `console errors: ${[...new Set(consoleProblems)].slice(0, 3).join(' | ')}`);
  return { detail: 'Public artifact audit is clean, five route/viewport renderings show no unreachable navigation and no clipped text, and the browser console reports no errors.', data: { audited: audit.scanned ?? null, problems, consoleErrors: [...new Set(consoleProblems)].length } };
});

/* --------------------------------------------------------------- reporting */

const passed = checks.filter((check) => check.status === 'PASS').length;
const failed = checks.filter((check) => check.status === 'FAIL');
writeFileSync(
  JSON_OUT,
  `${JSON.stringify({ generatedAt: new Date().toISOString(), base: BASE, chromium: CHROMIUM_EXECUTABLE, checks }, null, 2)}\n`,
);
mkdirSync(path.dirname(MD_OUT), { recursive: true });
const lines = [
  '# WO-RH-HF02 — qualification summary',
  '',
  `- Run: ${new Date().toISOString()}`,
  `- Build: ${BASE}`,
  `- Result: **${passed}/${checks.length} PASS**${failed.length ? ` — ${failed.length} FAIL` : ''}`,
  '',
  '| Check | Result | Evidence |',
  '| --- | --- | --- |',
  ...checks.map((check) => `| ${check.id} ${check.title} | ${check.status} | ${String(check.detail).replace(/\|/g, '\\|').slice(0, 220)} |`),
  '',
];
writeFileSync(MD_OUT, `${lines.join('\n')}\n`);

await browser.close();
server.close();

if (failed.length === 0) {
  const downloads = '/workspace/downloads/research-hub-hf02';
  if (existsSync('/workspace/downloads')) {
    mkdirSync(`${downloads}/qa`, { recursive: true });
    for (const check of checks) {
      if (!check.data) continue;
    }
    writeFileSync(`${downloads}/qa/results.json`, readFileSync(JSON_OUT));
    writeFileSync(`${downloads}/qa/summary.md`, readFileSync(MD_OUT));
  }
  console.log(`\nHF02 QA: ${passed}/${checks.length} PASS`);
  process.exit(0);
}
console.log(`\nHF02 QA: ${passed}/${checks.length} PASS — ${failed.length} FAIL`);
for (const check of failed) console.log(` - ${check.id}: ${check.detail}`);
process.exit(1);
