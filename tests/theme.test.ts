// @vitest-environment happy-dom
import { beforeEach, describe, expect, it } from 'vitest';
import { readText } from './helpers/dataset';

const source = readText('public/assets/hd2lab/hd2-theme.js');

function boot() {
  localStorage.clear();
  document.head.innerHTML = '<meta name="theme-color" content="#FAFAFD">';
  document.body.innerHTML = '<header><div class="header-actions" data-hd2-theme-slot></div></header>';
  document.documentElement.setAttribute('data-theme', 'light');
  delete (window as { HD2Theme?: unknown }).HD2Theme;
  window.eval(source);
}

describe('official HD2Lab theme runtime contract (BRAND-04)', () => {
  beforeEach(boot);

  it('exposes the documented global API and storage key', () => {
    expect(window.HD2Theme).toBeDefined();
    expect(window.HD2Theme?.key).toBe('hd2-theme');
    expect(typeof window.HD2Theme?.get).toBe('function');
    expect(typeof window.HD2Theme?.set).toBe('function');
    expect(typeof window.HD2Theme?.toggle).toBe('function');
  });

  it('defaults to light and docks the official switch into the React slot', () => {
    expect(window.HD2Theme?.get()).toBe('light');
    const slot = document.querySelector('[data-hd2-theme-slot]');
    const button = slot?.firstElementChild as HTMLElement | null;
    expect(button?.id).toBe('hd2ThemeToggle');
    expect(button?.className).toContain('hd2-theme-toggle--slide');
    expect(button?.getAttribute('role')).toBe('switch');
    expect(button?.getAttribute('aria-checked')).toBe('false');
  });

  it('set() applies the attribute, persistence, aria state and theme-color', () => {
    const events: string[] = [];
    window.addEventListener('hd2-theme-change', (event) => {
      events.push((event as CustomEvent<{ theme: string }>).detail.theme);
    });

    expect(window.HD2Theme?.set('dark')).toBe('dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
    expect(localStorage.getItem('hd2-theme')).toBe('dark');
    expect(document.querySelector('meta[name="theme-color"]')?.getAttribute('content')).toBe('#0B1020');
    expect(document.getElementById('hd2ThemeToggle')?.getAttribute('aria-checked')).toBe('true');

    expect(window.HD2Theme?.toggle()).toBe('light');
    expect(localStorage.getItem('hd2-theme')).toBe('light');
    expect(events).toEqual(['dark', 'light']);
  });

  it('set(theme, { persist: false }) does not change the stored value', () => {
    window.HD2Theme?.set('dark');
    window.HD2Theme?.set('light', { persist: false });
    expect(window.HD2Theme?.get()).toBe('light');
    expect(localStorage.getItem('hd2-theme')).toBe('dark');
  });

  it('follows a theme change made in another tab', () => {
    const event = new Event('storage') as Event & { key: string; newValue: string };
    event.key = 'hd2-theme';
    event.newValue = 'dark';
    window.dispatchEvent(event);
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('uses exactly one storage key', () => {
    window.HD2Theme?.set('dark');
    window.HD2Theme?.set('light');
    expect(Object.keys(localStorage)).toEqual(['hd2-theme']);
  });
});
