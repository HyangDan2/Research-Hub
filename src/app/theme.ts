import { useCallback, useEffect, useState } from 'react';

export type ThemeName = 'light' | 'dark';

declare global {
  interface Window {
    HD2Theme?: {
      key: string;
      get(): ThemeName;
      set(theme: ThemeName, options?: { persist?: boolean }): ThemeName;
      toggle(): ThemeName;
    };
  }
}

export function currentTheme(): ThemeName {
  return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
}

/**
 * The official runtime (`assets/hd2lab/hd2-theme.js`) docks its Sun/Moon switch
 * into `[data-hd2-theme-slot]`, which React renders. A classic `defer` script
 * would run before the React tree exists and fall back to the floating button,
 * so the byte-identical official file is loaded once after mount instead.
 */
export function ensureHd2Theme(baseUrl: string): Promise<void> {
  if (window.HD2Theme) return Promise.resolve();
  const existing = document.querySelector<HTMLScriptElement>('script[data-hd2-theme-runtime]');
  if (existing) {
    return new Promise((resolve) => {
      if (window.HD2Theme) resolve();
      else existing.addEventListener('load', () => resolve(), { once: true });
    });
  }
  return new Promise((resolve) => {
    const script = document.createElement('script');
    script.src = `${baseUrl}assets/hd2lab/hd2-theme.js`;
    script.async = false;
    script.dataset.hd2ThemeRuntime = 'true';
    script.addEventListener('load', () => resolve(), { once: true });
    script.addEventListener('error', () => resolve(), { once: true });
    document.head.appendChild(script);
  });
}

export function useTheme(): ThemeName {
  const [theme, setTheme] = useState<ThemeName>(() => currentTheme());

  useEffect(() => {
    const onChange = (event: Event) => {
      const detail = (event as CustomEvent<{ theme?: ThemeName }>).detail;
      setTheme(detail?.theme === 'dark' ? 'dark' : 'light');
    };
    window.addEventListener('hd2-theme-change', onChange);
    return () => window.removeEventListener('hd2-theme-change', onChange);
  }, []);

  return theme;
}

/**
 * Chart palette derived from the official design tokens, so a theme change
 * repaints the charts with the same source of truth as the rest of the UI.
 */
export function useChartPalette() {
  const theme = useTheme();

  return useCallback(() => {
    const styles = getComputedStyle(document.documentElement);
    const token = (name: string, fallback: string) => {
      const value = styles.getPropertyValue(name).trim();
      return value.length > 0 ? value : fallback;
    };
    return {
      theme,
      accent: token('--accent', theme === 'dark' ? '#A78BFA' : '#8B6CE8'),
      accentText: token('--accent-text', theme === 'dark' ? '#C4B5FD' : '#6B4CD6'),
      accentHover: token('--accent-hover', theme === 'dark' ? '#8B6CE8' : '#7655D9'),
      heat3: token('--heat-3', theme === 'dark' ? 'rgba(167, 139, 250, .72)' : '#9378FD'),
      muted: token('--muted', theme === 'dark' ? '#94A3C4' : '#68627A'),
      text: token('--text', theme === 'dark' ? '#EEF2FF' : '#1D192B'),
      textBody: token('--text-body', theme === 'dark' ? '#C6D0E9' : '#544E68'),
      border: token('--border', theme === 'dark' ? '#253154' : '#E8E4F2'),
      lineSoft: token('--line-soft', theme === 'dark' ? '#1E2947' : '#EFEBF7'),
      surface: token('--surface', theme === 'dark' ? '#12192E' : '#FFFFFF'),
      ok: token('--ok-dot', theme === 'dark' ? '#34D399' : '#16A34A'),
    };
  }, [theme])();
}

export type ChartPalette = ReturnType<typeof useChartPalette>;
