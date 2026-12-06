#!/usr/bin/env node
/**
 * WO-RH-UI-FINAL-CORRECTION — shell / occupancy / navigation / visual QA runner.
 *
 *   npm run build
 *   node scripts/qa-wo-ui-final.mjs --out=/tmp/qa --label=after [--only=equipment,shots]
 *
 * Serves `dist/` under the GitHub Pages subpath (/Research-Hub/) and measures the
 * real DOM bounding boxes the work order asks for:
 *   - Main Workspace Occupancy = main#workspace height / window.innerHeight
 *   - Header / nav / context bar / sub nav / footer heights
 *   - Hero (workspace header) height and primary-status badge rows
 *   - Drawer geometry, overlap, escape/backdrop/focus contract
 *   - body overflow, inaccessible controls, share-button occlusion
 * Every number written to measurements.json comes from a live page; nothing is
 * transcribed by hand.
 */
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};
const OUT = path.resolve(arg('out', '.qa/wo-final'));
const LABEL = arg('label', 'run');
const ONLY = (arg('only', '') || '').split(',').map((s) => s.trim()).filter(Boolean);
const wants = (section) => ONLY.length === 0 || ONLY.includes(section);

const DIST = path.resolve('dist');
if (!existsSync(path.join(DIST, 'index.html'))) {
  console.error('dist/index.html not found — run `npm run build` first.');
  process.exit(1);
}
mkdirSync(OUT, { recursive: true });
const SHOTS = path.join(OUT, 'shots');
mkdirSync(SHOTS, { recursive: true });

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

const browser = await chromium.launch({
  ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--font-render-hinting=none'],
});

const VIEWPORTS = [
  { name: 'fhd', width: 1920, height: 1080, cls: 'desktop' },
  { name: 'laptop', width: 1366, height: 768, cls: 'desktop' },
  { name: 'compact', width: 1280, height: 720, cls: 'desktop' },
  { name: 'tablet', width: 768, height: 1024, cls: 'tablet' },
  { name: 'mobile-l', width: 430, height: 932, cls: 'mobile' },
  { name: 'mobile', width: 390, height: 844, cls: 'mobile' },
  { name: 'mobile-s', width: 375, height: 667, cls: 'mobile' },
  { name: 'mobile-min', width: 320, height: 568, cls: 'mobile' },
];

const ROUTES = [
  { id: 'overview', path: '#/overview' },
  { id: 'research', path: '#/research/R-001' },
  { id: 'benchmarks', path: '#/benchmarks/R-001' },
  { id: 'publications', path: '#/publications' },
  { id: 'evidence', path: '#/evidence' },
  { id: 'roadmap', path: '#/roadmap' },
];

const consoleProblems = [];
const requestProblems = [];

async function open(route, { width, height, theme = 'light', touch = false }) {
  const context = await browser.newContext({
    viewport: { width, height },
    colorScheme: theme,
    hasTouch: touch || width < 900,
    isMobile: false,
  });
  await context.addInitScript((value) => {
    try {
      localStorage.setItem('hd2-theme', value);
    } catch {
      /* ignore */
    }
  }, theme);
  const page = await context.newPage();
  page.on('console', (m) => {
    if (m.type() === 'error') consoleProblems.push(`[${width}x${height} ${theme}] ${m.text()}`);
  });
  page.on('pageerror', (e) => consoleProblems.push(`[pageerror ${width}x${height} ${theme}] ${e.message}`));
  page.on('requestfailed', (r) => {
    if (r.url().startsWith(ORIGIN)) requestProblems.push(`[failed ${r.url()}] ${r.failure()?.errorText}`);
  });
  page.on('response', (r) => {
    if (r.url().startsWith(ORIGIN) && r.status() >= 400) requestProblems.push(`[${r.status()} ${r.url()}]`);
  });
  await page.goto(`${BASE}${route}`, { waitUntil: 'networkidle' });
  await page.waitForSelector('.app-shell');
  await page.waitForFunction(() => !document.querySelector('.data-state[role="status"]'), null, { timeout: 15000 });
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(500);
  return { context, page };
}

const rect = (el) => (el ? el.getBoundingClientRect().toJSON() : null);

/** Geometry probe — every selector is optional so the same script runs on both builds. */
async function probe(page) {
  return page.evaluate(() => {
    const q = (sel) => document.querySelector(sel);
    const r = (el) => (el ? el.getBoundingClientRect().toJSON() : null);
    const h = (el) => (el ? Math.round(el.getBoundingClientRect().height * 100) / 100 : null);
    const main = q('main#workspace') ?? q('.app-workspace');
    const vh = window.innerHeight;
    const vw = window.innerWidth;
    const doc = document.documentElement;
    const body = document.body;

    /* badge rows: distinct rounded top offsets among the primary status area */
    const badgeHost = q('.context-bar') ?? q('.detail-head');
    const badgeEls = badgeHost ? [...badgeHost.querySelectorAll('.badge')] : [];
    const rows = new Set(badgeEls.map((el) => Math.round(el.getBoundingClientRect().top / 4)));
    const badgeFont = badgeEls.length ? parseFloat(getComputedStyle(badgeEls[0]).fontSize) : null;

    /* every interactive control inside main: reachable at its own centre point */
    const controls = [...document.querySelectorAll('main#workspace a[href], main#workspace button, main#workspace [role="tab"]')];
    const unreachable = [];
    for (const el of controls) {
      const box = el.getBoundingClientRect();
      if (box.width === 0 || box.height === 0) continue;
      if (box.bottom < 0 || box.top > vh || box.right < 0 || box.left > vw) continue; // fully off-viewport
      const cx = Math.min(vw - 1, Math.max(0, box.left + box.width / 2));
      const cy = Math.min(vh - 1, Math.max(0, box.top + box.height / 2));
      const hit = document.elementFromPoint(cx, cy);
      if (!hit) {
        unreachable.push({ text: (el.textContent ?? '').trim().slice(0, 40), reason: 'no hit' });
        continue;
      }
      if (hit !== el && !el.contains(hit) && !hit.contains(el)) {
        unreachable.push({
          text: (el.textContent ?? '').trim().slice(0, 40),
          reason: `covered by ${hit.tagName.toLowerCase()}.${(hit.className || '').toString().split(' ')[0]}`,
        });
      }
    }

    /* horizontal overflow: an element past the viewport that no scroll/clip
       ancestor contains (children of a deliberate x-scroller are not defects) */
    const clipped = (el) => {
      for (let node = el.parentElement; node && node !== document.body; node = node.parentElement) {
        const style = getComputedStyle(node);
        if (/auto|scroll|hidden/.test(style.overflowX)) return true;
      }
      return false;
    };
    let widest = 0;
    let widestEl = null;
    for (const el of document.querySelectorAll('body *')) {
      const box = el.getBoundingClientRect();
      if (box.width === 0 || box.right <= vw + 1) continue;
      if (clipped(el)) continue;
      if (box.right - vw > widest) {
        widest = box.right - vw;
        widestEl = el.tagName.toLowerCase() + '.' + String(el.className || '').split(' ')[0];
      }
    }

    /* primary content region: what the workspace itself declares, else the known bodies */
    const candidates = [
      '[data-region="workspace-body"]',
      '.detail-scroll',
      '.reader__scroll',
      '.bench-body',
      '.evidence-body',
      '.evidence-grid',
      '.roadmap-grid',
      '.workspace-body',
      '.workspace-scroll',
      '.workspace-main__body',
      '.stage-detail',
      '.overview-grid',
    ];
    let content = null;
    let contentH = 0;
    for (const sel of candidates) {
      const el = q(sel);
      if (!el) continue;
      const hh = el.getBoundingClientRect().height;
      if (hh > contentH) {
        contentH = hh;
        content = sel;
      }
    }

    /* visible part of an element, clipped by every scrolling ancestor and the viewport */
    const visibleHeight = (el) => {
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
      top = Math.max(top, 0);
      bottom = Math.min(bottom, vh);
      return Math.max(0, Math.round((bottom - top) * 100) / 100);
    };

    /* nested vertical scrollers that actually overflow. Regions the work order
       allows to scroll (long reader, large table, detail card, sheet) are
       reported separately from workspace-level scrolling. */
    const ALLOWED = ['reader__scroll', 'table-scroll', 'metric-grid', 'is-scroll', 'sheet__body', 'modal__body', 'timeline'];

    const scrollers = [];
    const allowedScrollers = [];
    for (const el of document.querySelectorAll('main#workspace *, main#workspace')) {
      const style = getComputedStyle(el);
      if (!/auto|scroll/.test(style.overflowY)) continue;
      const over = el.scrollHeight - el.clientHeight;
      if (over <= 2 || el.getBoundingClientRect().height <= 0) continue;
      const classes = String(el.className || '');
      const entry = {
        el: el.tagName.toLowerCase() + '.' + classes.split(' ').filter(Boolean).join('.'),
        over,
        clientHeight: Math.round(el.clientHeight),
      };
      if (ALLOWED.some((token) => classes.includes(token))) allowedScrollers.push(entry);
      else scrollers.push(entry);
    }
    const contentEl = content ? q(content) : null;

    return {
      viewport: { width: vw, height: vh },
      appViewportHeight: vh,
      header: {
        total: h(q('.app-header')),
        brand: h(q('.app-header__brand')),
        nav: h(q('.app-header .top-nav')),
      },
      contextBar: h(q('.context-bar')) ?? h(q('.detail-head')),
      subNav: h(q('.subnav-row')) ?? h(q('.subnav')),
      main: {
        height: main ? Math.round(main.getBoundingClientRect().height * 100) / 100 : null,
        occupancy: main ? Math.round((main.getBoundingClientRect().height / vh) * 10000) / 100 : null,
      },
      footer: h(q('.status-bar')),
      hero: {
        height: h(q('.detail-head')) ?? h(q('.context-bar')),
        hasDescription: Boolean(q('.detail-head__desc, .context-bar__desc')),
        badgeRows: rows.size,
        badgeCount: badgeEls.length,
        badgeFontSize: badgeFont,
      },
      primaryContent: {
        selector: content,
        height: Math.round(contentH * 100) / 100,
        visible: contentEl ? visibleHeight(contentEl) : null,
        occupancy: contentEl ? Math.round((visibleHeight(contentEl) / vh) * 10000) / 100 : null,
        scrollOverflow: contentEl ? contentEl.scrollHeight - contentEl.clientHeight : null,
      },
      scrollers,
      allowedScrollers,
      scrollTotal: scrollers.reduce((sum, item) => sum + item.over, 0),
      overflow: {
        docScrollY: doc.scrollHeight - doc.clientHeight,
        docScrollX: doc.scrollWidth - doc.clientWidth,
        bodyScrollY: body.scrollHeight - body.clientHeight,
        widestOverflowPx: Math.round(widest * 100) / 100,
        widestOverflowEl: widestEl,
      },
      unreachableCount: unreachable.length,
      unreachable: unreachable.slice(0, 6),
      fonts: { minHeading: null },
      shareButton: r(q('.hd2-share')),
    };
  });
}

async function drawerProbe(page, captureName) {
  const opener = await page.$('.menu-button, [data-nav-toggle]');
  if (!opener) return { available: false };
  await opener.click();
  await page.waitForTimeout(500);
  if (captureName) await shot(page, captureName);
  const data = await page.evaluate(() => {
    const panel = document.querySelector('.nav-drawer .overlay__panel, .overlay__panel, .drawer__panel');
    const backdrop = document.querySelector('.overlay__backdrop, .drawer__backdrop');
    const header = document.querySelector('.app-header');
    const vh = window.innerHeight;
    const vw = window.innerWidth;
    if (!panel) return { available: true, missingPanel: true };
    const box = panel.getBoundingClientRect();

    /* sample a grid inside the panel: everything visible there must belong to the panel */
    let foreign = 0;
    const samples = [];
    for (let y = box.top + 8; y < Math.min(box.bottom, vh) - 8; y += Math.max(12, (box.height - 16) / 24)) {
      for (let x = box.left + 8; x < Math.min(box.right, vw) - 8; x += Math.max(12, (box.width - 16) / 8)) {
        const hit = document.elementFromPoint(x, y);
        if (!hit) continue;
        if (!panel.contains(hit) && hit !== panel) {
          foreign += 1;
          if (samples.length < 4) samples.push(hit.tagName.toLowerCase() + '.' + String(hit.className || '').split(' ')[0]);
        }
      }
    }

    const panelOverflows = panel.scrollHeight - panel.clientHeight;
    return {
      available: true,
      panelRect: box.toJSON(),
      backdropRect: backdrop ? backdrop.getBoundingClientRect().toJSON() : null,
      headerRect: header ? header.getBoundingClientRect().toJSON() : null,
      panelCoversHeader: box.top <= (header ? header.getBoundingClientRect().top + 1 : 0),
      panelHeight: Math.round(box.height * 100) / 100,
      viewportHeight: vh,
      panelHeightRatio: Math.round((box.height / vh) * 10000) / 100,
      bodyContentVisibleInsidePanel: foreign,
      foreignSamples: samples,
      panelInternalOverflow: panelOverflows,
      panelContainsBodyText: /Benchmark Pending|Research question|Intelligence/.test(panel.textContent || ''),
      backdropCoversViewport: backdrop
        ? Math.round(backdrop.getBoundingClientRect().height) >= vh && Math.round(backdrop.getBoundingClientRect().width) >= vw
        : false,
      dialogRole: panel.getAttribute('role'),
      ariaHidden: document.querySelector('.nav-drawer, .drawer')?.getAttribute('aria-hidden') ?? null,
      focusedInside: panel.contains(document.activeElement),
    };
  });

  /* Escape closes and focus returns */
  await page.keyboard.press('Escape');
  await page.waitForTimeout(360);
  const afterEscape = await page.evaluate(() => {
    const panel = document.querySelector('.nav-drawer .overlay__panel, .overlay__panel, .drawer__panel');
    const open = panel ? panel.getBoundingClientRect().left < window.innerWidth - 2 : false;
    const active = document.activeElement;
    return {
      stillOpen: open,
      focusReturned: Boolean(active && (active.classList.contains('menu-button') || active.matches('[data-nav-toggle]'))),
      focusTag: active ? active.tagName.toLowerCase() + '.' + String(active.className || '').split(' ')[0] : null,
    };
  });

  return { ...data, afterEscape };
}

async function shot(page, name, fullPage = false) {
  const file = path.join(SHOTS, `${LABEL}-${name}.png`);
  await page.screenshot({ path: file, fullPage });
  return file;
}

const results = { label: LABEL, generatedAt: new Date().toISOString(), viewports: VIEWPORTS, routes: ROUTES, runs: [], drawer: {}, visual: {} };

/* ------------------------------------------------------------------ geometry */
if (wants('equipment')) {
  for (const vp of VIEWPORTS) {
    for (const theme of ['light', 'dark']) {
      for (const route of ROUTES) {
        const { context, page } = await open(route.path, { width: vp.width, height: vp.height, theme });
        const data = await probe(page);
        results.runs.push({ ...data, vp: vp.name, width: vp.width, height: vp.height, cls: vp.cls, theme, route: route.id });
        await context.close();
      }
    }
  }
}

/* -------------------------------------------------------------------- drawer */
if (wants('drawer')) {
  for (const vp of VIEWPORTS.filter((item) => item.width < 1000)) {
    for (const route of ['overview', 'publications', 'benchmarks']) {
      const { context, page } = await open(`#/${route === 'overview' ? 'overview' : route === 'publications' ? 'publications' : 'benchmarks/R-001'}`, {
        width: vp.width,
        height: vp.height,
      });
      const probeData = await drawerProbe(page, route === 'publications' ? `drawer-open-${vp.name}` : undefined);
      results.drawer[`${vp.name}-${route}`] = probeData;
      await context.close();
    }
  }
}

/* -------------------------------------------------------------------- visual */
if (wants('shots')) {
  const plan = [
    { vp: 'fhd', theme: 'light', route: 'overview' },
    { vp: 'fhd', theme: 'light', route: 'research' },
    { vp: 'fhd', theme: 'light', route: 'benchmarks' },
    { vp: 'fhd', theme: 'light', route: 'publications' },
    { vp: 'fhd', theme: 'light', route: 'evidence' },
    { vp: 'fhd', theme: 'light', route: 'roadmap' },
    { vp: 'fhd', theme: 'dark', route: 'overview' },
    { vp: 'fhd', theme: 'dark', route: 'benchmarks' },
    { vp: 'laptop', theme: 'light', route: 'benchmarks' },
    { vp: 'tablet', theme: 'light', route: 'research' },
    { vp: 'mobile', theme: 'light', route: 'overview' },
    { vp: 'mobile', theme: 'light', route: 'research' },
    { vp: 'mobile', theme: 'light', route: 'benchmarks' },
    { vp: 'mobile', theme: 'light', route: 'publications' },
    { vp: 'mobile', theme: 'light', route: 'evidence' },
    { vp: 'mobile', theme: 'light', route: 'roadmap' },
    { vp: 'mobile', theme: 'dark', route: 'overview' },
    { vp: 'mobile', theme: 'dark', route: 'benchmarks' },
    { vp: 'mobile-s', theme: 'light', route: 'research' },
    { vp: 'mobile-min', theme: 'light', route: 'benchmarks' },
    { vp: 'mobile-min', theme: 'light', route: 'overview' },
  ];
  for (const item of plan) {
    const vp = VIEWPORTS.find((v) => v.name === item.vp);
    const route = ROUTES.find((r) => r.id === item.route);
    const { context, page } = await open(route.path, { width: vp.width, height: vp.height, theme: item.theme });
    results.visual[`${item.route}-${item.vp}-${item.theme}`] = await shot(page, `${item.route}-${item.vp}-${item.theme}`);
    await context.close();
  }

  /* state screens: drawer open, archive reader, evidence detail, context details */
  const states = [
    { name: 'menu-open', vp: 'mobile', route: '#/overview', theme: 'light', click: '[data-nav-toggle]' },
    { name: 'archive-reader', vp: 'mobile', route: '#/publications/PR-001', theme: 'light' },
    { name: 'evidence-detail', vp: 'mobile', route: '#/evidence?experiment=E-002', theme: 'light' },
    { name: 'context-details', vp: 'fhd', route: '#/benchmarks/R-001', theme: 'light', click: '.context-bar__info' },
    { name: 'toc-open', vp: 'fhd', route: '#/publications/PR-001', theme: 'light', click: '.doc-head button[aria-label="Table of contents"]' },
    { name: 'research-methodology', vp: 'fhd', route: '#/research/R-001?view=methodology', theme: 'light' },
    { name: 'benchmark-latency', vp: 'mobile', route: '#/benchmarks/R-001?view=latency', theme: 'light' },
  ];
  for (const item of states) {
    const vp = VIEWPORTS.find((v) => v.name === item.vp);
    const { context, page } = await open(item.route, { width: vp.width, height: vp.height, theme: item.theme });
    if (item.click) {
      await page.click(item.click);
      await page.waitForTimeout(500);
    }
    results.visual[item.name] = await shot(page, item.name);
    await context.close();
  }
}

/* --------------------------------------------------------------------- history */
if (wants('history')) {
  const { context, page } = await open('#/overview', { width: 390, height: 844 });
  const trail = [];
  for (const target of ['#/research/R-001', '#/benchmarks/R-001', '#/publications']) {
    await page.goto(`${BASE}${target}`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(250);
    trail.push(await page.evaluate(() => location.hash));
  }
  const back = [];
  for (let i = 0; i < 2; i += 1) {
    await page.goBack();
    await page.waitForTimeout(300);
    back.push(await page.evaluate(() => location.hash));
  }
  const forward = [];
  for (let i = 0; i < 2; i += 1) {
    await page.goForward();
    await page.waitForTimeout(300);
    forward.push(await page.evaluate(() => location.hash));
  }
  const deep = await open('#/benchmarks/R-001', { width: 390, height: 844 });
  await deep.page.reload({ waitUntil: 'networkidle' });
  await deep.page.waitForTimeout(600);
  const deepState = await deep.page.evaluate(() => ({
    hash: location.hash,
    hasWorkspace: Boolean(document.querySelector('main#workspace .panel, main#workspace [data-workspace]')),
    title: document.title,
  }));
  results.history = { trail, back, forward, deepLink: deepState };
  await deep.context.close();
  await context.close();
}

results.consoleProblems = consoleProblems;
results.requestProblems = requestProblems;
writeFileSync(path.join(OUT, 'measurements.json'), JSON.stringify(results, null, 2));
await browser.close();
server.close();

/* ---------------------------------------------------------------- console sum */
console.log(`\n[${LABEL}] wrote ${path.join(OUT, 'measurements.json')}`);
const pick = (cls, theme) =>
  results.runs.filter((r) => r.cls === cls && r.theme === theme && (r.route === 'benchmarks' || r.route === 'overview'));
for (const cls of ['desktop', 'mobile']) {
  for (const theme of ['light']) {
    for (const run of pick(cls, theme)) {
      console.log(
        `${String(run.vp).padEnd(10)} ${run.route.padEnd(12)} occ=${String(run.main.occupancy).padStart(6)}%  body=${String(run.primaryContent.occupancy).padStart(6)}% chrome=${String(
          run.hero.height ?? 0,
        ).padStart(6)} sub=${String(run.subNav).padStart(5)} scroll=${String(run.scrollTotal).padStart(5)} docY=${run.overflow.docScrollY} x=${run.overflow.widestOverflowPx} unreach=${run.unreachableCount}`,
      );
    }
  }
}
const drawerDefects = Object.entries(results.drawer).filter(([, d]) => d.available && (d.bodyContentVisibleInsidePanel > 0 || !d.panelCoversHeader || d.panelHeightRatio < 90));
console.log(`drawer probes: ${Object.keys(results.drawer).length}, defective: ${drawerDefects.length}`);
console.log(`console errors: ${consoleProblems.length}, failed requests: ${requestProblems.length}`);
