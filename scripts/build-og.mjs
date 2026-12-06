#!/usr/bin/env node
/**
 * Builds the Research Hub Open Graph image (1200×630) from the official design
 * tokens — no stock image, no generated picture, no invented measurements.
 *
 *   node scripts/build-og.mjs
 *
 * Output:
 *   public/og/research-hub-og.svg   vector source (authoritative)
 *   public/og/research-hub-og.png   1200×630 raster used by og:image
 *
 * The radar in the drawing shows the grid only, with "N/A / Not measured" — the
 * published dataset has no measured run, so no polygon, marker or score may
 * appear in a share preview either (FIX-08 / FIX-09).
 */
import { writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const W = 1200;
const H = 630;

const T = {
  bg: '#FAFAFD',
  bg2: '#F4F1FC',
  surface: '#FFFFFF',
  border: '#E8E4F2',
  lineSoft: '#EFEBF7',
  text: '#1D192B',
  body: '#544E68',
  muted: '#68627A',
  secondary: '#7C7690',
  accent: '#8B6CE8',
  accentText: '#6B4CD6',
  accentSoft: '#F1ECFE',
  heat1: '#DACFFF',
  ok: '#15803D',
  okSoft: '#E8F8EE',
};

const SANS = "'Liberation Sans', 'FreeSans', system-ui, sans-serif";
const MONO = "'Liberation Mono', 'FreeMono', ui-monospace, monospace";

/* ---------- geometry ---------- */

const RADAR = { cx: 900, cy: 320, r: 92 };
const AXES = ['Retrieval', 'Memory', 'Reasoning', 'Tool Usage', 'Verification', 'Efficiency'];

function point(index, ratio, radius = RADAR.r) {
  const angle = -Math.PI / 2 + (Math.PI * 2 * index) / 6;
  return [RADAR.cx + Math.cos(angle) * radius * ratio, RADAR.cy + Math.sin(angle) * radius * ratio];
}

const ring = (ratio) =>
  AXES.map((_, index) => point(index, ratio).map((value) => value.toFixed(1)).join(',')).join(' ');

function radarLayer() {
  const rings = [0.2, 0.4, 0.6, 0.8, 1]
    .map((ratio) => `    <polygon points="${ring(ratio)}" fill="none" stroke="${T.lineSoft}" stroke-width="1.2" />`)
    .join('\n');

  const axes = AXES.map((_, index) => {
    const [x, y] = point(index, 1);
    return `    <line x1="${RADAR.cx}" y1="${RADAR.cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="${T.border}" stroke-width="1.2" />`;
  }).join('\n');

  const ticks = [20, 40, 60, 80, 100]
    .map((value, index) => {
      const y = RADAR.cy - RADAR.r * ((index + 1) / 5);
      return `    <text x="${RADAR.cx - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-family="${MONO}" font-size="11" fill="${T.muted}">${value}</text>`;
    })
    .join('\n');

  const labels = AXES.map((label, index) => {
    const [x, y] = point(index, 1.19, RADAR.r);
    const angle = -Math.PI / 2 + (Math.PI * 2 * index) / 6;
    const cosine = Math.cos(angle);
    const anchor = Math.abs(cosine) < 0.2 ? 'middle' : cosine > 0 ? 'start' : 'end';
    return `    <text x="${x.toFixed(1)}" y="${(y + 4).toFixed(1)}" text-anchor="${anchor}" font-family="${SANS}" font-size="13" fill="${T.muted}">${label}</text>`;
  }).join('\n');

  return `${rings}\n${axes}\n${ticks}\n${labels}`;
}

const svg = `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="HD2Lab Research Hub">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="${T.bg}" />
      <stop offset="0.62" stop-color="${T.bg2}" />
      <stop offset="1" stop-color="${T.accentSoft}" />
    </linearGradient>
    <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${T.accent}" stop-opacity="0.10" />
      <stop offset="1" stop-color="${T.accent}" stop-opacity="0" />
    </linearGradient>
  </defs>

  <rect width="${W}" height="${H}" fill="url(#bg)" />
  <rect x="0" y="0" width="${W}" height="6" fill="${T.accent}" />
  <rect x="40" y="40" width="${W - 80}" height="${H - 80}" rx="24" fill="${T.surface}" stroke="${T.border}" />
  <rect x="40" y="40" width="${W - 80}" height="180" rx="24" fill="url(#fade)" />

  <!-- official Skew Mark (17×22, 3px/2px, skewY(-23deg)) at 2.4× -->
  <g transform="translate(96 96) skewY(-23)">
    <rect x="0" y="0" width="41" height="53" fill="none" stroke="${T.accent}" stroke-width="7.2" />
    <rect x="9.6" y="9.6" width="50.4" height="60" fill="none" stroke="${T.accent}" stroke-width="4.8" />
  </g>

  <text x="176" y="136" font-family="${SANS}" font-size="48" font-weight="bold" letter-spacing="-1.6" fill="${T.text}">HD2Lab</text>
  <line x1="352" y1="100" x2="352" y2="140" stroke="${T.border}" stroke-width="2" />
  <text x="372" y="132" font-family="${SANS}" font-size="19" fill="${T.muted}">Research Hub</text>

  <text x="96" y="262" font-family="${MONO}" font-size="13" letter-spacing="3.2" fill="${T.accentText}">HD2LAB · RESEARCH HUB</text>
  <text x="96" y="336" font-family="${SANS}" font-size="66" font-weight="bold" letter-spacing="-2.4" fill="${T.text}">Research Hub</text>
  <text x="96" y="384" font-family="${SANS}" font-size="19" fill="${T.body}">Independent research on AI orchestration,</text>
  <text x="96" y="410" font-family="${SANS}" font-size="19" fill="${T.body}">intelligence augmentation, and computational engineering.</text>

  <!-- status chips — the same facts the context bar shows -->
  <g font-family="${SANS}" font-size="15">
    <rect x="96" y="448" width="86" height="34" rx="17" fill="${T.accentSoft}" stroke="${T.border}" />
    <text x="139" y="470" text-anchor="middle" fill="${T.accentText}" font-weight="bold">R-001</text>

    <rect x="192" y="448" width="106" height="34" rx="17" fill="${T.surface}" stroke="${T.border}" />
    <text x="245" y="470" text-anchor="middle" fill="${T.body}">Phase 0</text>

    <rect x="308" y="448" width="196" height="34" rx="17" fill="${T.surface}" stroke="${T.border}" />
    <text x="406" y="470" text-anchor="middle" fill="${T.secondary}">Benchmark Pending</text>
  </g>

  <text x="96" y="552" font-family="${MONO}" font-size="14" letter-spacing="5" fill="${T.muted}">BEYOND DIMENSIONS.</text>

  <!-- intelligence scorecard, drawing only: nothing measured, nothing invented -->
  <rect x="700" y="132" width="400" height="366" rx="20" fill="${T.surface}" stroke="${T.border}" />
  <text x="728" y="174" font-family="${MONO}" font-size="11" letter-spacing="2.2" fill="${T.muted}">HDAI INTELLIGENCE SCORECARD</text>

  <rect x="1002" y="156" width="72" height="26" rx="13" fill="${T.surface}" stroke="${T.border}" />
  <text x="1038" y="174" text-anchor="middle" font-family="${SANS}" font-size="12" fill="${T.secondary}">N/A</text>

  ${radarLayer().replace(/^/gm, '  ')}

  <g font-family="${SANS}" font-size="12.5" fill="${T.body}">
    <circle cx="734" cy="458" r="3.5" fill="none" stroke="${T.muted}" stroke-width="1.2" />
    <text x="746" y="462">6 dimensions · 0 measured</text>
    <text x="746" y="482" font-family="${MONO}" font-size="10.5" letter-spacing="1.4" fill="${T.muted}">NOT MEASURED · NO SCORE PUBLISHED</text>
  </g>

  <text x="1104" y="552" text-anchor="end" font-family="${MONO}" font-size="13" fill="${T.secondary}">hyangdan2.github.io/Research-Hub</text>
</svg>
`;

const outDir = path.resolve('public/og');
mkdirSync(outDir, { recursive: true });
writeFileSync(path.join(outDir, 'research-hub-og.svg'), svg);

const browser = await chromium.launch({
  ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--font-render-hinting=none', '--force-color-profile=srgb'],
});
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
await page.setContent(
  `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;background:${T.bg};width:${W}px;height:${H}px;overflow:hidden}svg{display:block}</style></head><body>${svg}</body></html>`,
  { waitUntil: 'load' },
);
await page.evaluate(() => document.fonts.ready);
await page.waitForTimeout(150);
await page.screenshot({ path: path.join(outDir, 'research-hub-og.png'), clip: { x: 0, y: 0, width: W, height: H } });
await browser.close();

console.log('wrote public/og/research-hub-og.svg and public/og/research-hub-og.png');
