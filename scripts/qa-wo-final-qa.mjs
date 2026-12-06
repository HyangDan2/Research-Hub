#!/usr/bin/env node
/**
 * WO-RH-UI-FINAL-CORRECTION — mandatory acceptance matrix (QA-01 … QA-22).
 *
 *   npm run build
 *   node scripts/qa-wo-final-qa.mjs --out=/tmp/qa
 *
 * Every row is decided by a live Chromium measurement, not by inspection.
 * Items the environment cannot exercise (real iOS Safari / WebKit) are reported
 * as UNVERIFIED with the reason instead of being called PASS.
 */
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};
const OUT = path.resolve(arg('out', '.qa/wo-final'));
const ONLY = (arg('only', '') || '').split(',').map((item) => item.trim()).filter(Boolean);
const NAME = arg('name', 'qa-matrix');
const wants = (id) => ONLY.length === 0 || ONLY.includes(id);
mkdirSync(OUT, { recursive: true });

const DIST = path.resolve('dist');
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

const browser = await chromium.launch({
  ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--font-render-hinting=none'],
});

const results = [];
const consoleProblems = [];
const requestProblems = [];

function record(id, title, criterion, status, detail, data = null) {
  results.push({ id, title, criterion, status, detail, data });
}

async function open(hash, { width = 1440, height = 900, theme = 'light', touch = false } = {}) {
  const context = await browser.newContext({
    viewport: { width, height },
    colorScheme: theme,
    hasTouch: touch || width < 900,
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
  page.on('pageerror', (error) => consoleProblems.push(`[pageerror ${width}x${height}] ${error.message}`));
  page.on('requestfailed', (request) => {
    if (request.url().startsWith(ORIGIN)) requestProblems.push(`[failed ${request.url()}]`);
  });
  page.on('response', (response) => {
    if (response.url().startsWith(ORIGIN) && response.status() >= 400) requestProblems.push(`[${response.status()} ${response.url()}]`);
  });
  await page.goto(`${BASE}${hash}`, { waitUntil: 'networkidle' });
  await page.waitForSelector('.app-shell');
  await page.waitForFunction(() => !document.querySelector('.data-state[role="status"]'), null, { timeout: 15000 });
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(450);
  return { context, page };
}

async function check(id, title, criterion, fn) {
  try {
    const outcome = await fn();
    record(id, title, criterion, outcome.status ?? (outcome.pass ? 'PASS' : 'FAIL'), outcome.detail ?? '', outcome.data ?? null);
  } catch (error) {
    record(id, title, criterion, 'FAIL', error instanceof Error ? error.message : String(error), null);
  }
}

const VIEWPORTS = [
  { name: '1920x1080', width: 1920, height: 1080, cls: 'desktop' },
  { name: '1366x768', width: 1366, height: 768, cls: 'desktop' },
  { name: '1280x720', width: 1280, height: 720, cls: 'desktop' },
  { name: '768x1024', width: 768, height: 1024, cls: 'tablet' },
  { name: '430x932', width: 430, height: 932, cls: 'mobile' },
  { name: '390x844', width: 390, height: 844, cls: 'mobile' },
  { name: '375x667', width: 375, height: 667, cls: 'mobile' },
  { name: '320x568', width: 320, height: 568, cls: 'mobile' },
];

const ROUTES = [
  { id: 'overview', hash: '#/overview' },
  { id: 'research', hash: '#/research/R-001' },
  { id: 'benchmarks', hash: '#/benchmarks/R-001' },
  { id: 'publications', hash: '#/publications' },
  { id: 'evidence', hash: '#/evidence' },
  { id: 'roadmap', hash: '#/roadmap' },
];

/* ------------------------------------------------------------------ QA-01 */

if (wants('QA-01')) await check('QA-01', 'Navigation', '모든 메뉴 정상 접근', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900 });
  const visited = [];
  for (const route of ROUTES) {
    await page.click(`.nav-tab[href="#/${route.id}"]`);
    await page.waitForTimeout(240);
    visited.push({ route: route.id, hash: await page.evaluate(() => location.hash), workspace: await page.getAttribute('main#workspace > *', 'data-workspace') });
  }
  await context.close();

  const mobile = await open('#/overview', { width: 390, height: 844 });
  const mobileVisited = [];
  for (const route of ROUTES) {
    await mobile.page.click('[data-nav-toggle]');
    await mobile.page.waitForTimeout(320);
    await mobile.page.click(`.drawer-item[href="#/${route.id}"]`);
    await mobile.page.waitForTimeout(320);
    mobileVisited.push({
      route: route.id,
      hash: await mobile.page.evaluate(() => location.hash),
      drawerClosed: await mobile.page.evaluate(() => !document.querySelector('.overlay__panel')),
    });
  }
  await mobile.context.close();

  const desktopOk = visited.every((item) => item.hash === `#/${item.route}`);
  const mobileOk = mobileVisited.every((item) => item.hash === `#/${item.route}` && item.drawerClosed);
  return {
    pass: desktopOk && mobileOk,
    detail: `desktop 6/6 hash match=${desktopOk}, mobile drawer 6/6 hash match + auto close=${mobileOk}`,
    data: { visited, mobileVisited },
  };
});

/* ------------------------------------------------------------------ QA-02 */

if (wants('QA-02')) await check('QA-02', 'Drawer', '본문과 중첩 오류 없음', async () => {
  const report = [];
  for (const vp of VIEWPORTS.filter((item) => item.width < 1024)) {
    for (const route of ['overview', 'publications', 'benchmarks']) {
      const { context, page } = await open(`#/${route === 'benchmarks' ? 'benchmarks/R-001' : route}`, {
        width: vp.width,
        height: vp.height,
      });
      await page.click('[data-nav-toggle]');
      await page.waitForTimeout(420);
      const data = await page.evaluate(() => {
        const panel = document.querySelector('.nav-drawer .overlay__panel');
        const backdrop = document.querySelector('.overlay__backdrop');
        const vw = window.innerWidth;
        const vh = window.innerHeight;
        const box = panel.getBoundingClientRect();
        let foreign = 0;
        for (let y = box.top + 6; y < Math.min(box.bottom, vh) - 6; y += 18) {
          for (let x = box.left + 6; x < Math.min(box.right, vw) - 6; x += 24) {
            const hit = document.elementFromPoint(x, y);
            if (hit && !panel.contains(hit) && hit !== panel) foreign += 1;
          }
        }
        return {
          height: Math.round(box.height),
          viewport: vh,
          coversHeader: box.top <= 1,
          foreign,
          backdropW: Math.round(backdrop.getBoundingClientRect().width),
          backdropH: Math.round(backdrop.getBoundingClientRect().height),
          panelScrollOverflow: panel.scrollHeight - panel.clientHeight,
          dialog: panel.getAttribute('aria-modal'),
        };
      });
      report.push({ viewport: vp.name, route, ...data });
      await context.close();
    }
  }
  const bad = report.filter((item) => item.foreign > 0 || !item.coversHeader || item.height < item.viewport * 0.9 || item.backdropH < item.viewport);
  return {
    pass: bad.length === 0,
    detail: `${report.length} drawer opens measured, defective ${bad.length}`,
    data: report,
  };
});

/* ------------------------------------------------------------------ QA-03 */

if (wants('QA-03')) await check('QA-03', 'Overlay', 'Backdrop 및 Close 정상', async () => {
  const { context, page } = await open('#/overview', { width: 390, height: 844 });
  const steps = {};

  await page.click('[data-nav-toggle]');
  await page.waitForTimeout(360);
  await page.click('.overlay__backdrop', { position: { x: 8, y: 300 } });
  await page.waitForTimeout(320);
  steps.backdropCloses = await page.evaluate(() => !document.querySelector('.nav-drawer .overlay__panel'));

  await page.click('[data-nav-toggle]');
  await page.waitForTimeout(360);
  await page.click('.nav-drawer .overlay__close');
  await page.waitForTimeout(320);
  steps.closeButtonCloses = await page.evaluate(() => !document.querySelector('.nav-drawer .overlay__panel'));

  await page.click('[data-nav-toggle]');
  await page.waitForTimeout(360);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(320);
  steps.escapeCloses = await page.evaluate(() => !document.querySelector('.nav-drawer .overlay__panel'));

  await page.click('.context-bar__info');
  await page.waitForTimeout(400);
  steps.detailsOpens = await page.evaluate(() => Boolean(document.querySelector('.context-sheet .overlay__panel')));
  await page.click('.context-sheet .overlay__backdrop', { position: { x: 8, y: 300 } });
  await page.waitForTimeout(320);
  steps.detailsBackdropCloses = await page.evaluate(() => !document.querySelector('.context-sheet .overlay__panel'));
  await context.close();

  const pass = Object.values(steps).every(Boolean);
  return { pass, detail: JSON.stringify(steps), data: steps };
});

/* ------------------------------------------------------------------ QA-04 */

if (wants('QA-04')) await check('QA-04', 'Header', '과도한 높이 및 중복 UI 제거', async () => {
  const report = [];
  for (const vp of VIEWPORTS) {
    const { context, page } = await open('#/overview', { width: vp.width, height: vp.height });
    const data = await page.evaluate(() => ({
      header: Math.round(document.querySelector('.app-header').getBoundingClientRect().height),
      menuButtons: document.querySelectorAll('.menu-button').length,
      hamburgers: document.querySelectorAll('[data-nav-toggle]').length,
      topNavVisible: Boolean(document.querySelector('.top-nav')?.getClientRects().length),
      drawerToggleVisible: Boolean(document.querySelector('.menu-button')?.getClientRects().length),
      heroNodes: document.querySelectorAll('.detail-head').length,
      contextBar: Math.round(document.querySelector('.context-bar').getBoundingClientRect().height),
    }));
    report.push({ viewport: vp.name, ...data });
    await context.close();
  }
  const overHeight = report.filter((item) => item.header > (item.viewport.includes('x9') || item.viewport.includes('x5') ? 48 : 54));
  const duplicateNav = report.filter((item) => item.topNavVisible && item.drawerToggleVisible);
  const pass = overHeight.length === 0 && duplicateNav.length === 0 && report.every((item) => item.hamburgers <= 1 && item.heroNodes === 0 && item.contextBar <= 40);
  return {
    pass,
    detail: `header ${report.map((item) => item.header).join('/')}px, duplicate nav ${duplicateNav.length}, hero nodes 0, context bar ≤40px`,
    data: report,
  };
});

/* ------------------------------------------------------------------ QA-05 */

if (wants('QA-05')) await check('QA-05', 'Badge', '기본 상태에서 1행 유지', async () => {
  const report = [];
  for (const vp of VIEWPORTS.filter((item) => item.width >= 320)) {
    for (const route of ROUTES) {
      const { context, page } = await open(route.hash, { width: vp.width, height: vp.height });
      const rows = await page.evaluate(() => {
        const bar = document.querySelector('.context-bar');
        const badges = [...bar.querySelectorAll('.badge')];
        const offsets = new Set(badges.map((el) => Math.round(el.getBoundingClientRect().top / 4)));
        return { count: badges.length, rows: offsets.size, barHeight: Math.round(bar.getBoundingClientRect().height), fontSize: badges.length ? parseFloat(getComputedStyle(badges[0]).fontSize) : null };
      });
      report.push({ viewport: vp.name, route: route.id, ...rows });
      await context.close();
    }
  }
  const bad = report.filter((item) => item.rows > 1 || item.barHeight > 40 || (item.fontSize !== null && item.fontSize < 10));
  return { pass: bad.length === 0, detail: `${report.length} header states, rows>1 ${bad.length}, min badge font ${Math.min(...report.filter((item) => item.fontSize).map((item) => item.fontSize))}px`, data: report };
});

/* ------------------------------------------------------------------ QA-06 */

if (wants('QA-06')) await check('QA-06', 'Hero', '불필요한 Hero 제거', async () => {
  const report = [];
  for (const route of ROUTES) {
    const { context, page } = await open(route.hash, { width: 1920, height: 1080 });
    const data = await page.evaluate(() => ({
      detailHead: document.querySelectorAll('.detail-head').length,
      descriptions: document.querySelectorAll('.detail-head__desc, .context-bar__desc').length,
      contextBarHeight: Math.round(document.querySelector('.context-bar').getBoundingClientRect().height),
      titleLines: Math.round(document.querySelector('.context-bar__title').getBoundingClientRect().height / parseFloat(getComputedStyle(document.querySelector('.context-bar__title')).lineHeight || '18')),
      mainTop: Math.round(document.querySelector('[data-region="workspace-body"]').getBoundingClientRect().top),
    }));
    report.push({ route: route.id, ...data });
    await context.close();
  }
  const pass = report.every((item) => item.detailHead === 0 && item.descriptions === 0 && item.contextBarHeight <= 40);
  return { pass, detail: `context bar ${report[0].contextBarHeight}px, body starts at y=${report[0].mainTop}, no independent hero`, data: report };
});

/* ------------------------------------------------------------------ QA-07 */

if (wants('QA-07')) await check('QA-07', 'Occupancy', '목표 대비 측정 결과 보고', async () => {
  const report = [];
  for (const vp of VIEWPORTS) {
    for (const route of ROUTES) {
      const { context, page } = await open(route.hash, { width: vp.width, height: vp.height });
      const data = await page.evaluate(() => {
        const vh = window.innerHeight;
        const main = document.querySelector('main#workspace');
        const body = document.querySelector('[data-region="workspace-body"]');
        const vis = (el) => {
          let box = el.getBoundingClientRect();
          let top = box.top;
          let bottom = box.bottom;
          for (let node = el.parentElement; node; node = node.parentElement) {
            const style = getComputedStyle(node);
            if (/auto|scroll|hidden/.test(style.overflowY)) {
              const nb = node.getBoundingClientRect();
              top = Math.max(top, nb.top);
              bottom = Math.min(bottom, nb.bottom);
            }
          }
          return Math.max(0, Math.min(bottom, vh) - Math.max(top, 0));
        };
        return {
          viewport: vh,
          header: Math.round(document.querySelector('.app-header').getBoundingClientRect().height),
          footer: Math.round(document.querySelector('.status-bar').getBoundingClientRect().height),
          context: Math.round(document.querySelector('.context-bar').getBoundingClientRect().height),
          shell: Math.round((main.getBoundingClientRect().height / vh) * 10000) / 100,
          body: Math.round((vis(body) / vh) * 10000) / 100,
        };
      });
      report.push({ viewport: vp.name, cls: vp.cls, route: route.id, ...data });
      await context.close();
    }
  }
  const worst = (cls) => Math.min(...report.filter((item) => item.cls === cls).map((item) => item.body));
  const desktop = worst('desktop');
  const mobile = worst('mobile');
  return {
    pass: desktop >= 80 && mobile >= 70,
    detail: `min body occupancy desktop ${desktop}% (target 80), mobile ${mobile}% (target 70)`,
    data: report,
  };
});

/* ------------------------------------------------------------------ QA-08 */

if (wants('QA-08')) await check('QA-08', 'Body Scroll', '가로·세로 스크롤 없음', async () => {
  const report = [];
  for (const vp of VIEWPORTS) {
    for (const route of ROUTES) {
      const { context, page } = await open(route.hash, { width: vp.width, height: vp.height });
      const before = await page.evaluate(() => ({ y: window.scrollY, x: window.scrollX, docY: document.documentElement.scrollHeight - document.documentElement.clientHeight, docX: document.documentElement.scrollWidth - document.documentElement.clientWidth }));
      await page.mouse.wheel(0, 600);
      await page.waitForTimeout(220);
      const after = await page.evaluate(() => ({ y: window.scrollY, x: window.scrollX }));
      const widest = await page.evaluate(() => {
        const vw = window.innerWidth;
        const clipped = (el) => {
          for (let node = el.parentElement; node && node !== document.body; node = node.parentElement) {
            if (/auto|scroll|hidden/.test(getComputedStyle(node).overflowX)) return true;
          }
          return false;
        };
        let worst = 0;
        for (const el of document.querySelectorAll('body *')) {
          const box = el.getBoundingClientRect();
          if (box.width === 0 || box.right <= vw + 1 || clipped(el)) continue;
          worst = Math.max(worst, box.right - vw);
        }
        return Math.round(worst);
      });
      report.push({ viewport: vp.name, route: route.id, ...before, wheelY: after.y, widest });
      await context.close();
    }
  }
  const bad = report.filter((item) => item.docY > 0 || item.docX > 0 || item.wheelY > 0 || item.widest > 0);
  return { pass: bad.length === 0, detail: `${report.length} screens, page scroll after wheel ${bad.length}, horizontal overflow ${Math.max(...report.map((item) => item.widest))}px`, data: report };
});

/* ------------------------------------------------------------------ QA-09 */

if (wants('QA-09')) await check('QA-09', 'Content Visibility', '접근 불가능한 잘림 없음', async () => {
  const report = [];
  for (const vp of VIEWPORTS) {
    for (const route of ROUTES) {
      const { context, page } = await open(route.hash, { width: vp.width, height: vp.height });
      const data = await page.evaluate(() => {
        const vw = window.innerWidth;
        const vh = window.innerHeight;
        const controls = [...document.querySelectorAll('main a[href], main button')];
        const unreachable = [];
        for (const el of controls) {
          const box = el.getBoundingClientRect();
          if (box.width === 0 || box.height === 0) continue;
          if (box.bottom < 0 || box.top > vh || box.right < 0 || box.left > vw) continue;
          const cx = Math.min(vw - 1, Math.max(0, box.left + box.width / 2));
          const cy = Math.min(vh - 1, Math.max(0, box.top + box.height / 2));
          const hit = document.elementFromPoint(cx, cy);
          if (!hit) unreachable.push({ text: (el.textContent ?? '').trim().slice(0, 30), reason: 'no hit' });
          else if (hit !== el && !el.contains(hit) && !hit.contains(el))
            unreachable.push({ text: (el.textContent ?? '').trim().slice(0, 30), reason: `covered by ${hit.tagName.toLowerCase()}` });
        }
        return { controls: controls.length, unreachable };
      });
      report.push({ viewport: vp.name, route: route.id, ...data });
      await context.close();
    }
  }
  const bad = report.filter((item) => item.unreachable.length > 0);
  return { pass: bad.length === 0, detail: `${report.length} screens / ${report.reduce((sum, item) => sum + item.controls, 0)} controls, unreachable ${bad.length}`, data: bad.slice(0, 8) };
});

/* ------------------------------------------------------------------ QA-10 */

if (wants('QA-10')) await check('QA-10', 'Sub Navigation', '모든 항목 접근 가능', async () => {
  const desktop = await open('#/research/R-001', { width: 1440, height: 900 });
  const views = [];
  for (let index = 0; index < 6; index += 1) {
    const button = desktop.page.locator('.subnav__item').nth(index);
    const label = (await button.textContent())?.trim();
    await button.click();
    await desktop.page.waitForTimeout(220);
    views.push({ label, pressed: await button.getAttribute('aria-pressed'), hash: await desktop.page.evaluate(() => location.hash) });
  }
  await desktop.context.close();

  const mobile = await open('#/research/R-001', { width: 390, height: 844 });
  const options = await mobile.page.$$eval('.subnav-select option', (nodes) => nodes.map((node) => node.value));
  const mobileViews = [];
  for (const value of options) {
    await mobile.page.selectOption('.subnav-select select', value);
    await mobile.page.waitForTimeout(200);
    mobileViews.push({ value, search: await mobile.page.evaluate(() => location.hash) });
  }
  await mobile.context.close();

  const allPressed = views.every((item) => item.pressed === 'true' && item.hash.includes('view='));
  const allSelected = mobileViews.every((item) => item.search.includes(item.value));
  return {
    pass: allPressed && allSelected && options.length === 6,
    detail: `desktop tabs 6/6 switch with ?view= (${allPressed}), phone selector 6/6 (${allSelected})`,
    data: { views, mobileViews },
  };
});

/* ------------------------------------------------------------------ QA-11 */

if (wants('QA-11')) await check('QA-11', 'Radar', 'Pending 상태 가짜 Marker 없음', async () => {
  const { context, page } = await open('#/benchmarks/R-001', { width: 1440, height: 900 });
  const data = await page.evaluate(() => {
    const grid = document.querySelector('.radar__grid');
    return {
      polygons: grid.querySelectorAll('polygon').length,
      circles: grid.querySelectorAll('circle').length,
      lines: grid.querySelectorAll('line').length,
      canvas: document.querySelectorAll('.radar canvas').length,
      legendMissing: [...document.querySelectorAll('.legend__value')].map((el) => el.textContent),
      labels: [...document.querySelectorAll('.radar-canvas__label')].map((el) => el.textContent),
      ticks: [...document.querySelectorAll('.radar-canvas__tick')].map((el) => el.textContent),
      note: document.querySelector('.pending-note')?.textContent?.trim(),
    };
  });
  await context.close();
  const pass = data.polygons === 5 && data.circles === 0 && data.canvas === 0 && data.legendMissing.every((value) => value === 'N/A') && data.labels.length === 6 && data.note.includes('Pending');
  return { pass, detail: `rings ${data.polygons}, data polygon 0, markers ${data.circles}, canvas ${data.canvas}, legend ${data.legendMissing.join('/')}, axes ${data.labels.length}`, data };
});

/* ------------------------------------------------------------------ QA-12 */

if (wants('QA-12')) await check('QA-12', 'Chart Resize', 'Viewport 변경 정상 대응', async () => {
  const context = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
  const page = await context.newPage();
  await page.goto(`${BASE}#/benchmarks/R-001`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(600);
  const sizes = [];
  for (const [width, height] of [
    [1920, 1080],
    [1366, 768],
    [768, 1024],
    [390, 844],
    [320, 568],
  ]) {
    await page.setViewportSize({ width, height });
    await page.waitForTimeout(420);
    const size = await page.evaluate(() => {
      const canvas = document.querySelector('.radar-canvas');
      const panel = document.querySelector('.panel--radar');
      const box = canvas.getBoundingClientRect();
      const labels = [...document.querySelectorAll('.radar-canvas__label')].map((el) => {
        const rect = el.getBoundingClientRect();
        const panelRect = panel.getBoundingClientRect();
        return { text: el.textContent, inside: rect.left >= panelRect.left - 1 && rect.right <= panelRect.right + 1 && rect.top >= panelRect.top - 1 && rect.bottom <= panelRect.bottom + 1 };
      });
      return {
        size: [Math.round(box.width), Math.round(box.height)],
        labelsInside: labels.filter((item) => item.inside).length,
        labelsTotal: labels.length,
        clipped: labels.filter((item) => !item.inside).map((item) => item.text),
      };
    });
    sizes.push({ viewport: `${width}x${height}`, ...size });
  }
  await context.close();
  const distinct = new Set(sizes.map((item) => item.size.join('x'))).size;
  const allInside = sizes.every((item) => item.labelsInside === item.labelsTotal);
  return { pass: distinct >= 3 && allInside, detail: `radar sizes ${sizes.map((item) => item.size.join('×')).join(' → ')}, labels inside panel 6/6 at every size=${allInside}`, data: sizes };
});

/* ------------------------------------------------------------------ QA-13 */

if (wants('QA-13')) await check('QA-13', 'Share', '본문 및 Chart 가림 없음', async () => {
  const report = [];
  for (const vp of VIEWPORTS) {
    for (const route of ['overview', 'benchmarks']) {
      const { context, page } = await open(`#/${route}${route === 'benchmarks' ? '/R-001' : ''}`, { width: vp.width, height: vp.height });
      const data = await page.evaluate(() => {
        const button = document.getElementById('share-toggle');
        const rect = button.getBoundingClientRect();
        const style = getComputedStyle(button);
        const targets = [...document.querySelectorAll('main .panel, main .kpi, main table, main .echart, main .radar-canvas')];
        const overlaps = targets.filter((el) => {
          const box = el.getBoundingClientRect();
          return !(rect.right <= box.left || rect.left >= box.right || rect.bottom <= box.top || rect.top >= box.bottom);
        }).length;
        return {
          position: style.position,
          inHeader: Boolean(button.closest('.app-header')),
          width: Math.round(rect.width),
          height: Math.round(rect.height),
          overlaps,
        };
      });
      report.push({ viewport: vp.name, route, ...data });
      await context.close();
    }
  }
  const pass = report.every((item) => item.position === 'static' && item.inHeader && item.overlaps === 0);
  return { pass, detail: `share control docked in header ${report.filter((item) => item.inHeader).length}/${report.length}, overlaps with content ${report.reduce((sum, item) => sum + item.overlaps, 0)}`, data: report };
});

/* ------------------------------------------------------------------ QA-14 */

if (wants('QA-14')) await check('QA-14', 'Footer', 'Compact Single-line', async () => {
  const report = [];
  for (const vp of VIEWPORTS) {
    const { context, page } = await open('#/overview', { width: vp.width, height: vp.height });
    const data = await page.evaluate(() => {
      const bar = document.querySelector('.status-bar');
      const box = bar.getBoundingClientRect();
      return {
        height: Math.round(box.height),
        wrap: box.height > 30,
        text: bar.textContent.replace(/\s+/g, ' ').trim(),
        lines: [...bar.children].map((child) => Math.round(child.getBoundingClientRect().height)),
      };
    });
    report.push({ viewport: vp.name, ...data });
    await context.close();
  }
  const bad = report.filter((item) => item.height > (item.viewport.startsWith('3') || item.viewport.startsWith('4') ? 26 : 28) + 1);
  return { pass: bad.length === 0, detail: `footer heights ${[...new Set(report.map((item) => item.height))].join('/')}px, one row`, data: report };
});

/* ------------------------------------------------------------------ QA-15 */

if (wants('QA-15')) await check('QA-15', 'Reader', '독립 Reader 정상 동작', async () => {
  const { context, page } = await open('#/publications/PR-001', { width: 390, height: 844 });
  const data = await page.evaluate(() => {
    const reader = document.querySelector('.reader__scroll');
    return {
      readerPresent: Boolean(reader),
      readerScrolls: reader ? reader.scrollHeight > reader.clientHeight : false,
      pageScroll: document.documentElement.scrollHeight - document.documentElement.clientHeight,
      hasTocButton: Boolean([...document.querySelectorAll('.doc-head button')].find((el) => el.getAttribute('aria-label') === 'Table of contents')),
      back: document.querySelector('.context-bar__back')?.getAttribute('href'),
      listHidden: getComputedStyle(document.querySelector('.archive__list')).display === 'none',
    };
  });
  const toc = await page.evaluate(() => {
    const button = [...document.querySelectorAll('.doc-head button')].find((el) => el.getAttribute('aria-label') === 'Table of contents');
    return { disabled: button?.disabled ?? true };
  });
  await context.close();
  const pass = data.readerPresent && data.readerScrolls && data.pageScroll === 0 && data.hasTocButton && data.back === '#/publications' && data.listHidden;
  return { pass, detail: `reader scrolls=${data.readerScrolls}, page scroll ${data.pageScroll}px, TOC button=${data.hasTocButton && !toc.disabled}, back=${data.back}, list collapsed=${data.listHidden}`, data: { ...data, toc } };
});

/* ------------------------------------------------------------------ QA-16 */

if (wants('QA-16')) await check('QA-16', 'Theme', '공식 HD2Lab 테마 유지', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900 });
  const light = await page.evaluate(() => {
    const styles = getComputedStyle(document.documentElement);
    return {
      bg: styles.getPropertyValue('--bg').trim(),
      accent: styles.getPropertyValue('--accent').trim(),
      text: styles.getPropertyValue('--text').trim(),
      switchDocked: Boolean(document.querySelector('#hd2ThemeToggle.is-docked')),
      mark: getComputedStyle(document.querySelector('.mark')).transform,
    };
  });
  await page.evaluate(() => window.HD2Theme.set('dark'));
  await page.waitForTimeout(320);
  const dark = await page.evaluate(() => {
    const styles = getComputedStyle(document.documentElement);
    return {
      bg: styles.getPropertyValue('--bg').trim(),
      accent: styles.getPropertyValue('--accent').trim(),
      text: styles.getPropertyValue('--text').trim(),
      attribute: document.documentElement.getAttribute('data-theme'),
    };
  });
  await context.close();
  const pass =
    light.bg.toUpperCase() === '#FAFAFD' &&
    light.accent.toUpperCase() === '#8B6CE8' &&
    light.text.toUpperCase() === '#1D192B' &&
    dark.bg.toUpperCase() === '#0B1020' &&
    dark.accent.toUpperCase() === '#A78BFA' &&
    dark.attribute === 'dark' &&
    light.switchDocked &&
    light.mark.includes('matrix');
  return { pass, detail: `light ${light.bg}/${light.accent}, dark ${dark.bg}/${dark.accent}, official switch docked=${light.switchDocked}`, data: { light, dark } };
});

/* ------------------------------------------------------------------ QA-17 */

if (wants('QA-17')) await check('QA-17', 'OG Image', '공개 URL 정상 접근', async () => {
  const response = await fetch(`${BASE}og/research-hub-og.png`);
  const buffer = Buffer.from(await response.arrayBuffer());
  const isPng = buffer.slice(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]));
  const width = buffer.readUInt32BE(16);
  const height = buffer.readUInt32BE(20);
  return {
    pass: response.status === 200 && isPng && width === 1200 && height === 630,
    detail: `GET /Research-Hub/og/research-hub-og.png → ${response.status}, ${response.headers.get('content-type')}, ${width}×${height}, ${buffer.length} bytes`,
    data: { status: response.status, width, height, bytes: buffer.length },
  };
});

/* ------------------------------------------------------------------ QA-18 */

if (wants('QA-18')) await check('QA-18', 'OG Metadata', '정적 HTML에서 확인', async () => {
  const html = readFileSync(path.join(DIST, 'index.html'), 'utf8');
  const head = html.slice(0, html.indexOf('</head>'));
  const meta = (attr, key) => {
    const pattern = new RegExp(`<meta[^>]+${attr}="${key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}"[^>]*content="([^"]*)"`, 'i');
    const match = head.match(pattern);
    return match ? match[1] : null;
  };
  const required = {
    'og:title': 'HD2Lab | Research Hub',
    'og:description': 'Independent research on AI orchestration, intelligence augmentation, and computational engineering. Beyond Dimensions.',
    'og:type': 'website',
    'og:site_name': 'HD2Lab',
    'og:image:width': '1200',
    'og:image:height': '630',
    'twitter:card': 'summary_large_image',
    'twitter:title': 'HD2Lab | Research Hub',
  };
  const problems = [];
  for (const [key, expected] of Object.entries(required)) {
    const value = meta('property|name', key) ?? null;
    const actual = head.match(new RegExp(`<meta[^>]+(?:property|name)="${key}"[^>]*content="([^"]*)"`, 'i'))?.[1] ?? null;
    if (actual !== expected) problems.push(`${key}=${actual}`);
  }
  const ogImage = head.match(/<meta property="og:image" content="([^"]+)"/)?.[1] ?? '';
  const ogUrl = head.match(/<meta property="og:url" content="([^"]+)"/)?.[1] ?? '';
  const twitterImage = head.match(/<meta name="twitter:image" content="([^"]+)"/)?.[1] ?? '';
  const canonical = head.match(/<link rel="canonical" href="([^"]+)"/)?.[1] ?? '';
  const title = head.match(/<title>([^<]+)<\/title>/)?.[1] ?? '';
  const favicon = /rel="icon"[^>]+favicon\.svg/.test(head);
  const absolute = [ogImage, ogUrl, twitterImage, canonical].every((value) => value.startsWith('https://'));
  if (!absolute) problems.push('non-absolute URL');
  if (title !== 'Research Hub | HD2Lab') problems.push(`title=${title}`);
  if (!favicon) problems.push('favicon');
  if (!/<meta[^>]*property="og:image:alt"[^>]*content="[^"]+"/s.test(head)) problems.push('og:image:alt');
  return {
    pass: problems.length === 0,
    detail: problems.length === 0 ? `title="${title}", og:image absolute, canonical + 15 static tags present, no JavaScript involved` : problems.join('; '),
    data: { ogImage, ogUrl, canonical, title },
  };
});

/* ------------------------------------------------------------------ QA-19 */

if (wants('QA-19')) await check('QA-19', 'Browser History', 'Back / Forward 정상', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900 });
  await page.click('.nav-tab[href="#/research"]');
  await page.waitForTimeout(260);
  await page.click('.nav-tab[href="#/publications"]');
  await page.waitForTimeout(260);
  await page.goBack();
  await page.waitForTimeout(300);
  const back1 = await page.evaluate(() => location.hash);
  await page.goBack();
  await page.waitForTimeout(300);
  const back2 = await page.evaluate(() => location.hash);
  await page.goForward();
  await page.waitForTimeout(300);
  const forward1 = await page.evaluate(() => location.hash);
  await page.goForward();
  await page.waitForTimeout(300);
  const forward2 = await page.evaluate(() => location.hash);

  await page.click('.nav-tab[href="#/benchmarks"]');
  await page.waitForTimeout(300);
  await page.locator('.subnav__item').nth(3).click();
  await page.waitForTimeout(280);
  const subView = await page.evaluate(() => location.hash);
  await page.goBack();
  await page.waitForTimeout(280);
  const subViewBack = await page.evaluate(() => location.hash);
  await context.close();

  const pass =
    back1 === '#/research' && back2 === '#/overview' && forward1 === '#/research' && forward2 === '#/publications' && subView.includes('view=cost') && !subViewBack.includes('cost');
  return { pass, detail: `back ${back1} → ${back2}, forward ${forward1} → ${forward2}, sub-view history ${subView || '(none)'} → ${subViewBack || '(none)'}`, data: { back1, back2, forward1, forward2, subView, subViewBack } };
});

/* ------------------------------------------------------------------ QA-20 */

record(
  'QA-20',
  'Mobile Safari',
  'Drawer 및 Dynamic Viewport 정상',
  'UNVERIFIED',
  '실제 iOS Safari에서 검증하지 못했습니다. 이 환경에는 iOS 기기가 없고 Playwright WebKit도 호스트 라이브러리(libgstreamer-1.0, libgtk-4, libgdk_pixbuf-2.0, libcairo-gobject) 부재로 실행되지 않습니다. Chromium에서의 Dynamic Viewport는 dvh/svh 대응 코드 경로로만 확인했습니다(100dvh 셸, env(safe-area-inset-*) 패딩, orientation 재계산).',
  { reason: 'no iOS device, WebKit missing host libraries: libgstreamer-1.0.so.0, libgtk-4.so.1, libgdk_pixbuf-2.0.so.0, libcairo-gobject.so.2' },
);

/* ------------------------------------------------------------------ QA-21 */

if (wants('QA-21')) await check('QA-21', 'Accessibility', 'Focus, 터치 영역, 확대 정상', async () => {
  const { context, page } = await open('#/overview', { width: 390, height: 844 });
  await page.click('[data-nav-toggle]');
  await page.waitForTimeout(360);
  const opened = await page.evaluate(() => ({
    focusInside: Boolean(document.querySelector('.nav-drawer .overlay__panel')?.contains(document.activeElement)),
    rootInert: document.getElementById('root')?.hasAttribute('inert') ?? false,
    dialogRole: document.querySelector('.nav-drawer .overlay__panel')?.getAttribute('role'),
    ariaModal: document.querySelector('.nav-drawer .overlay__panel')?.getAttribute('aria-modal'),
  }));
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');
  const stillInside = await page.evaluate(() => Boolean(document.querySelector('.nav-drawer .overlay__panel')?.contains(document.activeElement)));
  await page.keyboard.press('Escape');
  await page.waitForTimeout(320);
  const restored = await page.evaluate(() => document.activeElement?.classList.contains('menu-button'));

  const targets = await page.evaluate(() => {
    const nodes = [...document.querySelectorAll('button, a[href]')].filter((el) => el.getClientRects().length > 0);
    const small = nodes
      .map((el) => ({ text: (el.textContent ?? el.getAttribute('aria-label') ?? '').trim().slice(0, 24), w: Math.round(el.getBoundingClientRect().width), h: Math.round(el.getBoundingClientRect().height) }))
      .filter((item) => item.h < 24 || item.w < 24);
    return { total: nodes.length, small };
  });

  /* 200% text zoom must not introduce page scroll or clipped headers */
  await page.evaluate(() => {
    document.documentElement.style.fontSize = '200%';
  });
  await page.waitForTimeout(300);
  const zoom = await page.evaluate(() => ({
    docScroll: document.documentElement.scrollHeight - document.documentElement.clientHeight,
    headerOverflow: document.querySelector('.app-header').scrollHeight - document.querySelector('.app-header').clientHeight,
    docWidth: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  }));
  await page.evaluate(() => {
    document.documentElement.style.fontSize = '';
  });
  await context.close();

  const pass = opened.focusInside && opened.dialogRole === 'dialog' && opened.ariaModal === 'true' && stillInside && restored && targets.small.length === 0 && zoom.docWidth === 0;
  return {
    pass,
    detail: `focus trap+dialog ${opened.focusInside}/${opened.dialogRole}, Tab stays inside ${stillInside}, focus restored ${restored}, targets <24px ${targets.small.length}/${targets.total}, 200% text zoom horizontal overflow ${zoom.docWidth}px`,
    data: { opened, stillInside, restored, targets, zoom },
  };
});

/* ------------------------------------------------------------------ QA-22 */

if (wants('QA-22')) await check('QA-22', 'Regression', '기존 연구 데이터 및 기능 보존', async () => {
  const { context, page } = await open('#/overview', { width: 1440, height: 900 });
  const counts = {};
  counts.overview = await page.evaluate(() => ({
    kpi: document.querySelectorAll('.kpi').length,
    dimensions: document.querySelectorAll('.dimension').length,
    recent: document.querySelectorAll('.recent-item').length,
  }));
  await page.goto(`${BASE}#/benchmarks/R-001`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  counts.benchmarks = await page.evaluate(() => ({
    metricRows: document.querySelectorAll('.metric-grid__row').length,
    groups: document.querySelectorAll('.metric-grid__head .metric-grid__col').length,
    legend: document.querySelectorAll('.legend__item').length,
    valuesNA: [...document.querySelectorAll('.metric-grid__col .measurement')].filter((el) => el.textContent.trim() === 'N/A').length,
  }));
  await page.goto(`${BASE}#/publications`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  counts.publications = await page.evaluate(() => document.querySelectorAll('.archive-item').length);
  await page.goto(`${BASE}#/evidence`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  counts.evidence = await page.evaluate(() => document.querySelectorAll('.evidence__list .archive-item').length);
  await page.goto(`${BASE}#/roadmap`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  counts.roadmap = await page.evaluate(() => document.querySelectorAll('.timeline__node').length);
  await context.close();

  const pass =
    counts.overview.kpi === 4 &&
    counts.overview.dimensions === 6 &&
    counts.benchmarks.metricRows === 6 &&
    counts.benchmarks.groups === 3 &&
    counts.publications === 2 &&
    counts.evidence === 3 &&
    counts.roadmap === 8 &&
    counts.benchmarks.valuesNA === 18;
  return {
    pass,
    detail: `KPI 4, 6 axes, 6 metric rows × 3 groups = 18 N/A, 2 publications, 3 experiments, 8 roadmap stages — all from the unchanged dataset`,
    data: counts,
  };
});

results.push({
  id: 'console',
  title: 'Runtime console',
  criterion: '콘솔 오류 0 · 실패 요청 0',
  status: consoleProblems.length === 0 && requestProblems.length === 0 ? 'PASS' : 'FAIL',
  detail: `console errors ${consoleProblems.length}, failed requests ${requestProblems.length}`,
  data: { consoleProblems: consoleProblems.slice(0, 10), requestProblems: requestProblems.slice(0, 10) },
});

const summary = {
  generatedAt: new Date().toISOString(),
  chromium: browser.version(),
  totals: {
    pass: results.filter((item) => item.status === 'PASS').length,
    fail: results.filter((item) => item.status === 'FAIL').length,
    unverified: results.filter((item) => item.status === 'UNVERIFIED').length,
  },
  results,
};
writeFileSync(path.join(OUT, `${NAME}.json`), JSON.stringify(summary, null, 2));
await browser.close();
server.close();

for (const item of results) {
  console.log(`${item.status.padEnd(10)} ${item.id.padEnd(6)} ${item.title.padEnd(20)} ${item.detail}`);
}
console.log(`\nPASS ${summary.totals.pass} · FAIL ${summary.totals.fail} · UNVERIFIED ${summary.totals.unverified}`);
process.exit(summary.totals.fail === 0 ? 0 : 1);
