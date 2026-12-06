#!/usr/bin/env node
/**
 * Turns the two measurement runs (before / after) into the comparison tables the
 * work order asks for. Every figure is read from measurements.json — none is
 * typed by hand.
 *
 *   node scripts/compare-wo-final.mjs --before=<dir> --after=<dir>
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

const arg = (name) => {
  const hit = process.argv.slice(2).find((item) => item.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : null;
};
const before = JSON.parse(readFileSync(path.join(path.resolve(arg('before')), 'measurements.json'), 'utf8'));
const after = JSON.parse(readFileSync(path.join(path.resolve(arg('after')), 'measurements.json'), 'utf8'));

const pick = (run, vp, route, theme = 'light') =>
  run.runs.find((item) => item.vp === vp && item.route === route && item.theme === theme);

const f = (value, digits = 2) => (typeof value === 'number' ? Number(value.toFixed(digits)) : value);

const rows = [];
function compare(label, vp, route, read) {
  const b = pick(before, vp, route);
  const a = pick(after, vp, route);
  if (!b || !a) return;
  rows.push({ label, viewport: vp, route, before: read(b), after: read(a) });
}

compare('Main Workspace Occupancy (shell row / viewport, %)', 'fhd', 'benchmarks', (r) => r.main.occupancy);
compare('Main Content Occupancy (declared body / viewport, %)', 'fhd', 'benchmarks', (r) => r.primaryContent.occupancy);
compare('Main Workspace Occupancy (shell row / viewport, %)', 'mobile', 'benchmarks', (r) => r.main.occupancy);
compare('Main Content Occupancy (declared body / viewport, %)', 'mobile', 'benchmarks', (r) => r.primaryContent.occupancy);
compare('Main Content Occupancy (declared body / viewport, %)', 'mobile-min', 'benchmarks', (r) => r.primaryContent.occupancy);
compare('Workspace header band height (px)', 'fhd', 'benchmarks', (r) => r.hero.height);
compare('Workspace header band height (px)', 'mobile', 'benchmarks', (r) => r.hero.height);
compare('Brand header height (px)', 'fhd', 'overview', (r) => r.header.total);
compare('Brand header height (px)', 'mobile', 'overview', (r) => r.header.total);
compare('Footer height (px)', 'fhd', 'overview', (r) => r.footer);
compare('Footer height (px)', 'mobile', 'overview', (r) => r.footer);
compare('Primary status badge rows in header', 'mobile', 'benchmarks', (r) => r.hero.badgeRows);
compare('Primary status badge count in header', 'mobile', 'benchmarks', (r) => r.hero.badgeCount);
compare('Workspace-level scroll needed (px)', 'mobile', 'overview', (r) => r.scrollTotal);
compare('Workspace-level scroll needed (px)', 'mobile-min', 'benchmarks', (r) => r.scrollTotal);
compare('Unreachable controls (count)', 'mobile', 'benchmarks', (r) => r.unreachableCount);
compare('Unreachable controls (count)', 'mobile-s', 'overview', (r) => r.unreachableCount);
compare('Horizontal overflow past viewport (px)', 'mobile-min', 'publications', (r) => r.overflow.widestOverflowPx);

const drawer = (run) => {
  const entries = Object.values(run.drawer);
  if (entries.length === 0) return null;
  return {
    probes: entries.length,
    minHeightRatio: Math.min(...entries.map((item) => item.panelHeightRatio ?? 0)),
    defective: entries.filter(
      (item) => (item.bodyContentVisibleInsidePanel ?? 0) > 0 || item.panelHeightRatio < 90 || item.backdropCoversViewport === false,
    ).length,
    internalOverflow: Math.max(...entries.map((item) => item.panelInternalOverflow ?? 0)),
  };
};

console.log('\n## Before / After\n');
console.log('| 항목 | Before | After | Delta |');
console.log('| --- | ---: | ---: | ---: |');
for (const row of rows) {
  const delta = typeof row.before === 'number' && typeof row.after === 'number' ? f(row.after - row.before) : '—';
  console.log(`| ${row.label} · ${row.viewport}/${row.route} | ${f(row.before)} | ${f(row.after)} | ${delta} |`);
}

const dBefore = drawer(before);
const dAfter = drawer(after);
if (dBefore && dAfter) {
  console.log(`| Drawer panel height / viewport (%) · 6 phone sizes | ${f(dBefore.minHeightRatio)} | ${f(dAfter.minHeightRatio)} | ${f(dAfter.minHeightRatio - dBefore.minHeightRatio)} |`);
  console.log(`| Drawer backdrop covers viewport · probes defective | ${dBefore.defective}/${dBefore.probes} | ${dAfter.defective}/${dAfter.probes} | ${dAfter.defective - dBefore.defective} |`);
  console.log(`| Drawer 內 content overflow (px) | ${dBefore.internalOverflow} | ${dAfter.internalOverflow} | ${dAfter.internalOverflow - dBefore.internalOverflow} |`);
}

console.log('\n## Per viewport: body occupancy (light)\n');
console.log('| Viewport | Route | Before % | After % | Delta |');
console.log('| --- | --- | ---: | ---: | ---: |');
for (const vp of ['fhd', 'laptop', 'compact', 'tablet', 'mobile-l', 'mobile', 'mobile-s', 'mobile-min']) {
  for (const route of ['overview', 'research', 'benchmarks', 'publications', 'evidence', 'roadmap']) {
    const b = pick(before, vp, route);
    const a = pick(after, vp, route);
    if (!b || !a) continue;
    console.log(
      `| ${vp} (${b.width}×${b.height}) | ${route} | ${f(b.primaryContent.occupancy)} | ${f(a.primaryContent.occupancy)} | ${f(a.primaryContent.occupancy - b.primaryContent.occupancy)} |`,
    );
  }
}
