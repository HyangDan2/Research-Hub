/**
 * Phase 0 — Web-HQ baseline capture (brand audit evidence).
 *
 * Takes the reference screens of the live HD2Lab Web-HQ at the two QA viewports
 * in both official themes, plus the header (Brand Lockup + Theme Switch) crops,
 * and records the computed design tokens / lockup geometry in measurements.json.
 *
 *   NODE_PATH=/workspace/AGPilot0007/node_modules \
 *     node scripts/capture-webhq-baseline.mjs
 *
 * Output: docs/qa/baseline/*.png + docs/qa/baseline/measurements.json
 */
import { chromium } from 'playwright';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const URL = 'https://hyangdan2.github.io/';
const OUT = path.resolve('docs/qa/baseline');

const VIEWPORTS = [
  { name: 'desktop', width: 1440, height: 900 },
  { name: 'mobile', width: 390, height: 844 },
];
const THEMES = ['light', 'dark'];

const MEASURE = () => {
  const cs = (el, props) => {
    if (!el) return null;
    const s = getComputedStyle(el);
    const out = {};
    for (const p of props) out[p] = s.getPropertyValue(p);
    return out;
  };
  const rect = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return {
      width: +r.width.toFixed(2),
      height: +r.height.toFixed(2),
      x: +r.x.toFixed(2),
      y: +r.y.toFixed(2),
    };
  };
  const rootStyle = getComputedStyle(document.documentElement);
  const tokenNames = [
    '--sans', '--mono', '--bg', '--background', '--surface', '--panel-soft',
    '--panel-raised', '--border', '--line-soft', '--text', '--text-body',
    '--muted', '--text-secondary', '--accent', '--accent-hover', '--accent-text',
    '--accent-soft',
  ];
  const tokens = {};
  for (const t of tokenNames) tokens[t] = rootStyle.getPropertyValue(t).trim();

  const mark = document.querySelector('.site-header .mark');
  const markAfter = mark ? getComputedStyle(mark, '::after') : null;
  const brand = document.querySelector('.site-header .brand');
  const brandName = document.querySelector('.site-header .brand-name');
  const brandTag = document.querySelector('.site-header .brand em');
  const header = document.querySelector('.site-header');
  const headerInner = document.querySelector('.site-header .header-inner');
  const themeSwitch = document.querySelector('#hd2ThemeToggle');
  const navTab = document.querySelector('.header-nav .nav-tab');
  const menuButton = document.querySelector('.menu-button');

  return {
    url: location.href,
    title: document.title,
    lang: document.documentElement.getAttribute('lang'),
    dataTheme: document.documentElement.getAttribute('data-theme'),
    localStorageTheme: (() => { try { return localStorage.getItem('hd2-theme'); } catch { return 'n/a'; } })(),
    hd2ThemeApi: {
      exists: typeof window.HD2Theme === 'object',
      methods: window.HD2Theme ? Object.keys(window.HD2Theme) : [],
      key: window.HD2Theme ? window.HD2Theme.key : null,
      get: window.HD2Theme ? window.HD2Theme.get() : null,
    },
    themeColorMeta: (document.querySelector('meta[name="theme-color"]') || {}).content || null,
    colorScheme: rootStyle.getPropertyValue('color-scheme').trim(),
    tokens,
    mark: {
      rect: rect(mark),
      style: cs(mark, ['border-top-width', 'border-top-style', 'border-top-color', 'transform', 'display']),
      after: markAfter
        ? {
            inset: [
              markAfter.top, markAfter.right, markAfter.bottom, markAfter.left,
            ].join(' '),
            borderWidth: markAfter.borderTopWidth,
            borderColor: markAfter.borderTopColor,
            content: markAfter.content,
          }
        : null,
    },
    brand: {
      rect: rect(brand),
      style: cs(brand, ['font-family', 'font-size', 'font-weight', 'letter-spacing', 'gap', 'color']),
      name: cs(brandName, ['font-size', 'font-weight', 'letter-spacing', 'color']),
      tag: cs(brandTag, ['font-size', 'font-weight', 'font-style', 'letter-spacing', 'color', 'border-left-width', 'border-left-color', 'padding-left']),
      tagText: brandTag ? brandTag.textContent.trim() : null,
    },
    header: {
      rect: rect(header),
      style: cs(header, ['background-color', 'backdrop-filter', 'border-bottom-width', 'border-bottom-color', 'position']),
      inner: rect(headerInner),
      innerStyle: cs(headerInner, ['min-height', 'width', 'padding-left', 'padding-right']),
    },
    themeSwitch: {
      rect: rect(themeSwitch),
      style: cs(themeSwitch, ['border-top-width', 'border-top-color', 'border-radius', 'background-color', 'width', 'height']),
      className: themeSwitch ? themeSwitch.className : null,
      role: themeSwitch ? themeSwitch.getAttribute('role') : null,
      ariaLabel: themeSwitch ? themeSwitch.getAttribute('aria-label') : null,
      thumb: cs(document.querySelector('.hd2-theme-thumb'), ['width', 'height', 'background-color', 'transform']),
    },
    navTab: {
      rect: rect(navTab),
      style: cs(navTab, ['font-size', 'font-weight', 'border-radius', 'padding', 'color']),
    },
    menuButton: {
      rect: rect(menuButton),
      display: menuButton ? getComputedStyle(menuButton).display : null,
      style: cs(menuButton, ['border-radius', 'width', 'height']),
    },
    bodyOverflow: getComputedStyle(document.body).overflow,
    scroll: {
      docScrollHeight: document.documentElement.scrollHeight,
      innerHeight: window.innerHeight,
    },
  };
};

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await chromium.launch();
  const measurements = { capturedAt: new Date().toISOString(), source: URL, runs: [] };

  for (const vp of VIEWPORTS) {
    for (const theme of THEMES) {
      const context = await browser.newContext({
        viewport: { width: vp.width, height: vp.height },
        deviceScaleFactor: 2,
        locale: 'en-US',
      });
      await context.addInitScript((t) => {
        try { window.localStorage.setItem('hd2-theme', t); } catch {}
      }, theme);
      const page = await context.newPage();
      await page.goto(URL, { waitUntil: 'load', timeout: 60000 });
      await page.waitForSelector('.site-header .mark', { timeout: 20000 });
      await page.waitForTimeout(1800); // let the theme switch inject and fonts settle

      const base = `${vp.name}-${theme}`;
      await page.screenshot({ path: path.join(OUT, `webhq-${base}.png`) });

      const headerBox = await page.locator('.site-header').boundingBox();
      if (headerBox) {
        await page.screenshot({
          path: path.join(OUT, `webhq-${base}-header.png`),
          clip: { x: 0, y: 0, width: headerBox.width, height: Math.ceil(headerBox.height) },
        });
      }
      const brandBox = await page.locator('.site-header .brand').boundingBox();
      if (brandBox) {
        await page.screenshot({
          path: path.join(OUT, `webhq-${base}-brand.png`),
          clip: {
            x: Math.max(0, brandBox.x - 8),
            y: Math.max(0, brandBox.y - 8),
            width: Math.ceil(brandBox.width + 16),
            height: Math.ceil(brandBox.height + 16),
          },
        });
      }

      const data = await page.evaluate(MEASURE);
      measurements.runs.push({ viewport: vp, theme, ...data });
      console.log(`captured ${base}`);
      await context.close();
    }
  }

  // Cross-tab / cross-page persistence + custom event contract check (desktop only)
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await page.goto(URL, { waitUntil: 'load' });
  await page.waitForFunction(() => !!window.HD2Theme, null, { timeout: 20000 });
  const contract = await page.evaluate(async () => {
    const log = {};
    let eventTheme = null;
    window.addEventListener('hd2-theme-change', (e) => { eventTheme = e.detail && e.detail.theme; });
    log.initial = window.HD2Theme.get();
    log.afterSetDark = window.HD2Theme.set('dark');
    await new Promise((r) => setTimeout(r, 60));
    log.eventThemeAfterSet = eventTheme;
    log.storageAfterSet = localStorage.getItem('hd2-theme');
    log.attrAfterSet = document.documentElement.getAttribute('data-theme');
    log.switchAria = (document.getElementById('hd2ThemeToggle') || {}).getAttribute
      ? document.getElementById('hd2ThemeToggle').getAttribute('aria-checked')
      : null;
    log.afterToggle = window.HD2Theme.toggle();
    await new Promise((r) => setTimeout(r, 60));
    log.storageAfterToggle = localStorage.getItem('hd2-theme');
    log.metaThemeColor = (document.querySelector('meta[name="theme-color"]') || {}).content;
    return log;
  });
  await page.waitForTimeout(300);
  await page.reload({ waitUntil: 'load' });
  contract.afterReloadAttr = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  contract.afterReloadStorage = await page.evaluate(() => localStorage.getItem('hd2-theme'));
  // second tab on the same origin picks up the storage event
  const page2 = await context.newPage();
  await page2.goto(URL, { waitUntil: 'load' });
  await page2.waitForFunction(() => !!window.HD2Theme, null, { timeout: 20000 });
  const tabA = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  const tabBBefore = await page2.evaluate(() => document.documentElement.getAttribute('data-theme'));
  // A → dark, B should follow through the storage event
  await page.evaluate(() => window.HD2Theme.set('dark'));
  await page2.waitForTimeout(800);
  const tabBAfter = await page2.evaluate(() => document.documentElement.getAttribute('data-theme'));
  // B → light, A should follow
  await page2.evaluate(() => window.HD2Theme.set('light'));
  await page.waitForTimeout(800);
  const tabAAfter = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  contract.crossTab = {
    initial: { tabA, tabB: tabBBefore },
    aToDark: { tabB: tabBAfter, synced: tabBAfter === 'dark' },
    bToLight: { tabA: tabAAfter, synced: tabAAfter === 'light' },
  };
  measurements.themeContract = contract;

  await context.close();
  await browser.close();

  await writeFile(path.join(OUT, 'measurements.json'), JSON.stringify(measurements, null, 2));
  console.log('wrote measurements.json');
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
