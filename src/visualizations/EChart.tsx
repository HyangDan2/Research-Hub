import * as echarts from 'echarts';
import type { EChartsOption } from 'echarts';
import { useEffect, useRef } from 'react';

/**
 * Mounts Apache ECharts and re-creates the instance whenever the option changes,
 * which includes a theme switch (the option carries token-derived colours).
 */
export function EChart({ option, ariaLabel, className = '' }: { option: EChartsOption; ariaLabel: string; className?: string }) {
  const hostRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    const chart = echarts.init(host, undefined, { renderer: 'canvas' });
    chart.setOption(option, true);

    const observer = new ResizeObserver(() => {
      chart.resize();
    });
    observer.observe(host);

    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [option]);

  return <div className={`echart ${className}`} ref={hostRef} role="img" aria-label={ariaLabel} />;
}
