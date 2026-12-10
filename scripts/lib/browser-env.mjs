/**
 * Browser launch settings for this QA container.
 *
 * The container has no root and no apt, so Playwright's host validation fails
 * even though the browsers run once the extracted shared libraries in
 * /workspace/.libs are on LD_LIBRARY_PATH. These are QA-environment details,
 * not product settings; docs/QA_HF02.md records them.
 */
import { existsSync } from 'node:fs';

process.env.PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS ??= '1';
const libs = ['/workspace/.libs', '/workspace/.libs/usr/lib/x86_64-linux-gnu'].filter((path) => existsSync(path));
if (libs.length) {
  process.env.LD_LIBRARY_PATH = [...libs, process.env.LD_LIBRARY_PATH].filter(Boolean).join(':');
}

export const CHROMIUM_EXECUTABLE =
  process.env.HF02_CHROMIUM ??
  [
    '/workspace/.cache/ms-playwright/chromium_headless_shell-1254/chrome-headless-shell-linux64/chrome-headless-shell',
    '/workspace/.cache/ms-playwright/chromium-1254/chrome-linux64/chrome',
    '/workspace/.cache/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-linux64/chrome-headless-shell',
  ].find((path) => existsSync(path));

export const LAUNCH_ARGS = ['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--font-render-hinting=none'];
