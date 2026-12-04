#!/usr/bin/env node
/**
 * Live verification for the deployed GitHub Pages site (post-deploy gate).
 *
 *   node scripts/verify-live.mjs [--url=https://hyangdan2.github.io/Research-Hub/]
 *                                [--shots=/workspace/downloads/research-hub-live]
 *                                [--json=/workspace/downloads/research-hub-live/results.json]
 *
 * Checks: HTTP status of the site + deep links, and in a real Chromium at
 * 1440x900 and 390x844 — console errors, page errors, failed requests,
 * document scroll / horizontal overflow, theme toggle + persistence.
 * Screenshots of every route go to --shots.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const hit = argv.find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : fallback;
};

const BASE = arg('url', 'https://hyangdan2.github.io/Research-Hub/').replace(/\/?$/, '/');
const SHOTS = path.resolve(arg('shots', '/workspace/downloads/research-hub-live'));
const JSON_OUT = path.resolve(arg('json', path.join(SHOTS, 'results.json')));

const ROUTES = ['', '#/overview', '#/research/R-001', '#/benchmarks/R-001', '#/publications', '#/evidence', '#/roadmap'];
const VIEWPORTS = [
  { name: 'desktop-1440x900', width: 1440, height: 900 },
  { name: 'mobile-390x844', width: 390, height: 844 },
];

const results = [];
const record = (check, ok, detail = '') => {
  results.push({ check, ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${check}${detail ? ` — ${detail}` : ''}`);
};

async function http(url) {
  const res = await fetch(url, { redirect: 'follow' });
  return { status: res.status, type: res.headers.get('content-type') || '' };
}

mkdirSync(SHOTS, { recursive: true });

/* ---------------------------------------------------------------- HTTP gate */
const root = await http(BASE);
record('http root', root.status === 200, `${root.status} ${root.type}`);
for (const route of ROUTES) {
  const target = route ? `${BASE}${route}` : BASE;
  const res = await http(target);
  // hash routes are served the same index.html; only the fragment differs
  record(`http ${route || '/'}`, res.status === 200, `${res.status}`);
}

/* ------------------------------------------------------------- browser gate */
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || undefined,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});

for (const vp of VIEWPORTS) {
  const context = await browser.newContext({
    viewport: { width: vp.width, height: vp.height },
    deviceScaleFactor: 2,
    isMobile: vp.name.startsWith('mobile'),
    hasTouch: vp.name.startsWith('mobile'),
  });
  const page = await context.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  const failedRequests = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(String(err)));
  page.on('requestfailed', (req) => failedRequests.push(`${req.url()} — ${req.failure()?.errorText}`));
  page.on('response', (res) => {
    if (res.status() >= 400) failedRequests.push(`${res.status()} ${res.url()}`);
  });

  for (const route of ROUTES) {
    const url = route ? `${BASE}${route}` : BASE;
    const label = route || 'root';
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(150);

    const metrics = await page.evaluate(() => {
      const doc = document.documentElement;
      const body = document.body;
      return {
        scrollY: Math.max(doc.scrollHeight - doc.clientHeight, 0),
        overflowX: Math.max(doc.scrollWidth - window.innerWidth, body ? body.scrollWidth - window.innerWidth : 0),
        bodyOverflow: body ? getComputedStyle(body).overflow : '',
        title: document.title,
        theme: doc.getAttribute('data-theme'),
        navTabs: document.querySelectorAll('[data-hd2-theme-slot]').length,
        header: !!document.querySelector('header'),
        textLen: (document.body?.innerText || '').trim().length,
      };
    });

    record(`${vp.name} ${label} scroll=0`, metrics.scrollY <= 1, `scrollY=${metrics.scrollY}`);
    record(`${vp.name} ${label} no h-overflow`, metrics.overflowX <= 1, `overflowX=${metrics.overflowX}`);
    record(`${vp.name} ${label} content`, metrics.textLen > 200, `text=${metrics.textLen} title=${metrics.title}`);

    const file = path.join(SHOTS, `${vp.name}-${label.replace(/[#/]/g, '_') || 'root'}.png`);
    await page.screenshot({ path: file, fullPage: false });
  }

  // theme toggle + persistence on the overview route
  await page.goto(`${BASE}#/overview`, { waitUntil: 'networkidle' });
  const before = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  const slotFound = (await page.locator('[data-hd2-theme-slot] button, button[data-hd2-theme-toggle]').count()) > 0;
  if (slotFound) {
    await page.locator('[data-hd2-theme-slot] button, button[data-hd2-theme-toggle]').first().click();
    await page.waitForTimeout(400);
  }
  const after = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  const stored = await page.evaluate(() => localStorage.getItem('hd2-theme'));
  record(`${vp.name} theme switch`, slotFound && before !== after, `${before} -> ${after} (slot=${slotFound})`);
  record(`${vp.name} theme persisted`, stored === after, `localStorage=${stored}`);
  await page.screenshot({ path: path.join(SHOTS, `${vp.name}-overview-theme-${after}.png`) });

  record(`${vp.name} console errors = 0`, consoleErrors.length === 0, consoleErrors.slice(0, 3).join(' | '));
  record(`${vp.name} page errors = 0`, pageErrors.length === 0, pageErrors.slice(0, 3).join(' | '));
  record(`${vp.name} failed requests = 0`, failedRequests.length === 0, failedRequests.slice(0, 3).join(' | '));

  await context.close();
}

await browser.close();

const failures = results.filter((item) => !item.ok);
writeFileSync(JSON_OUT, JSON.stringify({ base: BASE, checkedAt: new Date().toISOString(), results }, null, 2));
console.log(`\n${results.length - failures.length}/${results.length} checks passed · screenshots: ${SHOTS}`);
process.exit(failures.length === 0 ? 0 : 1);
