import type { EChartsOption } from 'echarts';
import type { ChartPalette } from '../app/theme';
import type { BenchmarkDataset, ResearchDocument } from '../domain/schema';
import type { RadarSeries } from '../domain/scorecard';

/** Series colours stay inside the official accent family (BRAND §10.4). */
export function seriesColor(palette: ChartPalette, index: number): string {
  return [palette.accent, palette.heat3, palette.accentText][index % 3];
}

function axisStyle(palette: ChartPalette) {
  return {
    axisLine: { lineStyle: { color: palette.border } },
    axisTick: { lineStyle: { color: palette.border } },
    axisLabel: { color: palette.muted, fontSize: 10.5 },
    splitLine: { lineStyle: { color: palette.lineSoft } },
    nameTextStyle: { color: palette.muted, fontSize: 11 },
  };
}

export function radarOption(
  research: ResearchDocument,
  benchmark: BenchmarkDataset,
  series: RadarSeries[],
  palette: ChartPalette,
): EChartsOption {
  return {
    animationDuration: 400,
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: palette.surface,
      borderColor: palette.border,
      textStyle: { color: palette.text, fontSize: 12 },
    },
    radar: {
      indicator: research.metrics.map((metric) => ({ name: metric.label, max: 100 })),
      center: ['50%', '52%'],
      radius: '64%',
      splitNumber: 5,
      shape: 'polygon',
      axisName: { color: palette.muted, fontSize: 11 },
      axisLine: { lineStyle: { color: palette.border } },
      splitLine: { lineStyle: { color: palette.lineSoft } },
      splitArea: { show: false },
    },
    series:
      series.length === 0
        ? []
        : [
            {
              type: 'radar',
              symbolSize: 6,
              data: series.map((entry) => {
                const index = benchmark.groups.findIndex((group) => group.id === entry.groupId);
                const group = benchmark.groups[index];
                const color = seriesColor(palette, index);
                return {
                  value: entry.values,
                  name: entry.label,
                  symbol: group?.marker ?? 'circle',
                  lineStyle: { width: 2, type: group?.lineStyle ?? 'solid', color },
                  itemStyle: { color },
                  areaStyle: { opacity: 0.08, color },
                };
              }),
            },
          ],
  };
}

/** Cartesian frame with no data: axes and grid only (no fake points). */
export function scatterOption(
  palette: ChartPalette,
  config: {
    xName: string;
    yName: string;
    xMax?: number;
    yMax?: number;
    points?: Array<{ name: string; x: number; y: number }>;
  },
): EChartsOption {
  const style = axisStyle(palette);
  return {
    animationDuration: 400,
    backgroundColor: 'transparent',
    grid: { top: 26, left: 46, right: 18, bottom: 38 },
    tooltip: { show: false },
    xAxis: {
      type: 'value',
      name: config.xName,
      nameLocation: 'middle',
      nameGap: 26,
      min: 0,
      max: config.xMax,
      ...style,
    },
    yAxis: {
      type: 'value',
      name: config.yName,
      nameLocation: 'middle',
      nameGap: 40,
      min: 0,
      max: config.yMax,
      ...style,
    },
    series:
      config.points && config.points.length > 0
        ? [
            {
              type: 'scatter',
              symbolSize: 10,
              data: config.points.map((point) => [point.x, point.y, point.name]),
              itemStyle: { color: palette.accent },
            },
          ]
        : [],
  };
}

export function barOption(
  palette: ChartPalette,
  config: { categories: string[]; values: Array<number | null>; unit: string; horizontal?: boolean },
): EChartsOption {
  const style = axisStyle(palette);
  const measured = config.values.some((value) => typeof value === 'number');
  const categoryAxis = {
    type: 'category' as const,
    data: config.categories,
    ...style,
  };
  const valueAxis = {
    type: 'value' as const,
    name: config.unit,
    ...style,
  };

  return {
    animationDuration: 400,
    backgroundColor: 'transparent',
    grid: config.horizontal ? { top: 16, left: 120, right: 24, bottom: 32 } : { top: 30, left: 46, right: 18, bottom: 30 },
    tooltip: { show: measured },
    xAxis: config.horizontal ? valueAxis : categoryAxis,
    yAxis: config.horizontal ? categoryAxis : valueAxis,
    series: measured
      ? [
          {
            type: 'bar',
            barMaxWidth: 26,
            data: config.values.map((value) => value ?? '-'),
            itemStyle: { color: palette.accent, borderRadius: [6, 6, 0, 0] },
          },
        ]
      : [],
  };
}

export function boxPlotOption(palette: ChartPalette, categories: string[]): EChartsOption {
  const style = axisStyle(palette);
  return {
    animationDuration: 400,
    backgroundColor: 'transparent',
    grid: { top: 24, left: 52, right: 18, bottom: 30 },
    tooltip: { show: false },
    xAxis: { type: 'category', data: categories, ...style },
    yAxis: { type: 'value', name: 'ms', ...style },
    series: [],
  };
}
