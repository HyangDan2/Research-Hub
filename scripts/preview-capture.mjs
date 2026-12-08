/**
 * Optional preview capture + scroll/console check (not part of the build).
 *
 *   npm run build
 *   npm i -D playwright-core            # once, locally
 *   node scripts/preview-capture.mjs    # writes .preview/*.png (gitignored)
 *
 * CHROMIUM_PATH can point at a Chromium/Chrome binary; without it Playwright
 * resolves its own download. This is the seed for the Phase 4 visual QA run.
 */
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const DIST = path.resolve('dist');
const OUT = path.resolve('.preview');
mkdirSync(OUT, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
};

const server = http.createServer((req, res) => {
  let urlPath = decodeURIComponent((req.url ?? '/').split('?')[0]);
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
const port = server.address().port;
const origin = `http://127.0.0.1:${port}`;
console.log('serving', origin);

const executablePath = process.env.CHROMIUM_PATH;
const browser = await chromium.launch({
  ...(executablePath ? { executablePath } : {}),
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--font-render-hinting=none'],
});

const VIEWPORTS = [
  [1920, 1080],
  [1440, 900],
  [1366, 768],
  [1280, 720],
  [1024, 768],
  [768, 1024],
  [390, 844],
  [320, 568],
];

const ROUTES = [
  ['overview', '#/overview'],
  ['research', '#/research/R-001'],
  ['benchmarks', '#/benchmarks/R-001'],
  ['publications', '#/publications/PR-001'],
  ['evidence', '#/evidence'],
  ['roadmap', '#/roadmap'],
  // Second registered track: the same workspaces must hold for a measured dataset.
  ['research-chai', '#/research/R-004'],
  ['benchmarks-chai', '#/benchmarks/R-004'],
  ['evidence-chai', '#/evidence/R-004'],
  ['roadmap-chai', '#/roadmap/R-004'],
];

const problems = [];

for (const theme of ['light', 'dark']) {
  for (const [width, height] of VIEWPORTS) {
    const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2, colorScheme: theme });
    await context.addInitScript((value) => {
      try {
        localStorage.setItem('hd2-theme', value);
      } catch {
        /* empty */
      }
    }, theme);
    const page = await context.newPage();
    page.on('console', (message) => {
      if (message.type() === 'error') problems.push(`[console ${width}x${height} ${theme}] ${message.text()}`);
    });
    page.on('pageerror', (error) => problems.push(`[pageerror ${width}x${height} ${theme}] ${error.message}`));

    await page.goto(`${origin}/Research-Hub/#/overview`, { waitUntil: 'networkidle' });
    await page.waitForSelector('.app-shell');
    await page.waitForTimeout(700);

    const measure = await page.evaluate(() => ({
      innerHeight: window.innerHeight,
      innerWidth: window.innerWidth,
      scrollHeight: document.documentElement.scrollHeight,
      bodyScroll: document.body.scrollHeight,
      theme: document.documentElement.getAttribute('data-theme'),
      switchDocked: Boolean(document.querySelector('.hd2-theme-switch.is-docked')),
      tabs: document.querySelectorAll('.nav-tab').length,
      workspaceScroll: (() => {
        const node = document.querySelector('.app-workspace');
        return node ? { client: node.clientHeight, scroll: node.scrollHeight } : null;
      })(),
      overflowX: document.documentElement.scrollWidth > window.innerWidth,
      text: document.querySelector('.app-workspace')?.textContent?.slice(0, 80) ?? '',
    }));

    if (measure.scrollHeight > measure.innerHeight + 1) {
      problems.push(`[scroll ${width}x${height} ${theme}] document ${measure.scrollHeight} > ${measure.innerHeight}`);
    }
    if (measure.overflowX) problems.push(`[overflow-x ${width}x${height} ${theme}] horizontal overflow`);
    if (measure.theme !== theme) problems.push(`[theme ${width}x${height}] expected ${theme}, got ${measure.theme}`);
    if (!measure.switchDocked) problems.push(`[theme-switch ${width}x${height} ${theme}] switch not docked`);
    if (measure.tabs !== 6 && width > 930) problems.push(`[nav ${width}x${height}] ${measure.tabs} tabs`);
    if (measure.text.trim().length === 0) problems.push(`[empty ${width}x${height} ${theme}] workspace empty`);
    if (!measure.text.includes('Research Hub')) problems.push(`[content ${width}x${height} ${theme}] unexpected workspace`);

    await page.screenshot({ path: path.join(OUT, `overview-${width}x${height}-${theme}.png`) });
    await context.close();
  }
}

// route + theme-switch interaction pass at desktop size
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
const page = await context.newPage();
page.on('pageerror', (error) => problems.push(`[pageerror routes] ${error.message}`));
await page.goto(`${origin}/Research-Hub/#/overview`, { waitUntil: 'networkidle' });
await page.waitForSelector('.hd2-theme-switch.is-docked');
await page.screenshot({ path: path.join(OUT, 'brand-header-light.png'), clip: { x: 0, y: 0, width: 1440, height: 100 } });

for (const [name, route] of ROUTES) {
  await page.goto(`${origin}/Research-Hub/${route}`, { waitUntil: 'networkidle' });
  await page.waitForSelector('.app-workspace');
  await page.waitForTimeout(600);
  const info = await page.evaluate(() => ({
    heading: document.querySelector('.detail-head__title, .overview-hero__title')?.textContent ?? '',
    scroll: document.documentElement.scrollHeight,
    inner: window.innerHeight,
    overflowX: document.documentElement.scrollWidth > window.innerWidth,
  }));
  if (info.scroll > info.inner + 1) problems.push(`[scroll route ${name}] ${info.scroll} > ${info.inner}`);
  if (info.overflowX) problems.push(`[overflow-x route ${name}]`);
  if (!info.heading) problems.push(`[heading route ${name}] missing`);
  await page.screenshot({ path: path.join(OUT, `route-${name}.png`) });
}

await page.goto(`${origin}/Research-Hub/#/overview`, { waitUntil: 'networkidle' });
await page.waitForSelector('.hd2-theme-switch.is-docked');
await page.click('#hd2ThemeToggle');
await page.waitForTimeout(600);
const darkState = await page.evaluate(() => ({
  theme: document.documentElement.getAttribute('data-theme'),
  stored: localStorage.getItem('hd2-theme'),
  meta: document.querySelector('meta[name="theme-color"]')?.getAttribute('content'),
}));
if (darkState.theme !== 'dark' || darkState.stored !== 'dark') problems.push(`[theme-switch toggle] ${JSON.stringify(darkState)}`);
await page.screenshot({ path: path.join(OUT, 'overview-after-toggle-dark.png') });

// reload keeps the theme (QA-05)
await page.reload({ waitUntil: 'networkidle' });
const afterReload = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
if (afterReload !== 'dark') problems.push(`[theme reload] expected dark, got ${afterReload}`);

await context.close();
await browser.close();
server.close();

console.log(problems.length === 0 ? 'ALL CHECKS PASSED' : `PROBLEMS (${problems.length}):\n${problems.join('\n')}`);
