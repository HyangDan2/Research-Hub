import { useCallback } from 'react';
import { useTheme } from '../app/theme';

/**
 * The HD2Lab sun/moon slide switch, drawn with the exact markup and classes of
 * the shared runtime (`assets/hd2lab/hd2-theme.js` + `hd2-theme.css`).
 *
 * The official runtime docks one toggle into the first `[data-hd2-theme-slot]`,
 * which is the header. The navigation drawer shows the HQ link too, and every
 * place that shows HQ keeps the switch immediately to its left, so the drawer
 * renders its own instance of the same switch. Both read and write the one
 * `data-theme` attribute and the one `hd2-theme-change` event, so they never
 * disagree (the runtime repaints its own button, this one repaints from state).
 */
const ICONS = {
  sun: (
    <>
      <circle cx="12" cy="12" r="4.1" />
      <path d="M12 2.7v2.3M12 19v2.3M2.7 12h2.3M19 12h2.3M5.4 5.4l1.6 1.6M17 17l1.6 1.6M18.6 5.4L17 7M7 17l-1.6 1.6" />
    </>
  ),
  moon: <path d="M20.4 14.4A8.6 8.6 0 0 1 9.6 3.6a8.6 8.6 0 1 0 10.8 10.8z" />,
};

export function ThemeSlideToggle({ className = '' }: { className?: string }) {
  const theme = useTheme();
  const dark = theme === 'dark';

  const toggle = useCallback(() => {
    if (window.HD2Theme) {
      window.HD2Theme.toggle();
      return;
    }
    /* the runtime has not loaded (offline, blocked): keep the switch working */
    const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try {
      window.localStorage.setItem('hd2-theme', next);
    } catch {
      /* private mode — the theme still applies for this page */
    }
    window.dispatchEvent(new CustomEvent('hd2-theme-change', { detail: { theme: next } }));
  }, []);

  return (
    <button
      type="button"
      role="switch"
      aria-checked={dark}
      aria-label="다크 모드"
      title={dark ? '라이트 모드로 전환' : '다크 모드로 전환 (네이비 & 라벤더)'}
      className={`hd2-theme-toggle hd2-theme-toggle--slide ${className}`.trim()}
      onClick={toggle}
    >
      <span className="hd2-theme-thumb" aria-hidden="true" />
      {(Object.keys(ICONS) as Array<keyof typeof ICONS>).map((name) => (
        <svg
          key={name}
          className="hd2-theme-ic"
          data-icon={name}
          viewBox="0 0 24 24"
          aria-hidden="true"
          focusable="false"
        >
          {ICONS[name]}
        </svg>
      ))}
    </button>
  );
}
