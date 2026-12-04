import { useMemo } from 'react';
import { useChartPalette } from '../app/theme';
import type { BenchmarkDataset } from '../domain/schema';
import { ChartFrame, PendingOverlay } from './ChartFrame';
import { EChart } from './EChart';
import { barOption, boxPlotOption, scatterOption } from './options';

function groupLabels(benchmark: BenchmarkDataset): string[] {
  return benchmark.groups.map((group) => group.label);
}

export function QualityCostChart({ benchmark }: { benchmark: BenchmarkDataset }) {
  const palette = useChartPalette();
  const points = useMemo(
    () =>
      benchmark.qualityCost.flatMap((point) =>
        typeof point.quality === 'number' && typeof point.costUsd === 'number'
          ? [{ name: `${point.runId} · ${point.groupId}`, x: point.quality, y: point.costUsd }]
          : [],
      ),
    [benchmark],
  );
  const option = useMemo(
    () => scatterOption(palette, { xName: 'Quality (0–100)', yName: 'Cost (USD)', xMax: 100, points }),
    [palette, points],
  );

  return (
    <ChartFrame
      title="Quality / Cost"
      description="품질은 정규화된 0–100 점수, 비용은 실행 1회당 USD입니다. 두 축이 모두 측정된 실행만 표시합니다."
      footnote="비용 대비 성공(Cost per Success)은 성공 표본이 0인 조건에서 N/A로 남깁니다."
    >
      <EChart option={option} ariaLabel="Quality versus cost scatter — no measured runs" />
      {points.length === 0 && <PendingOverlay />}
    </ChartFrame>
  );
}

export function TokenChart({ benchmark }: { benchmark: BenchmarkDataset }) {
  const palette = useChartPalette();
  const values = useMemo(() => benchmark.groups.map(() => null as number | null), [benchmark]);
  const option = useMemo(
    () => barOption(palette, { categories: groupLabels(benchmark), values, unit: 'tokens' }),
    [palette, benchmark, values],
  );

  return (
    <ChartFrame
      title="Token Consumption"
      description="과제당 평균 토큰 사용량(입력+출력)입니다. 토큰 예산과 컨텍스트 예산이 함께 공개된 실행만 비교합니다."
      footnote="토큰이 많다는 사실은 성능이 높다는 뜻이 아닙니다. 품질 축과 함께 해석합니다."
    >
      <EChart option={option} ariaLabel="Token consumption by group — no measured runs" />
      <PendingOverlay />
    </ChartFrame>
  );
}

export function LatencyChart({ benchmark }: { benchmark: BenchmarkDataset }) {
  const palette = useChartPalette();
  const option = useMemo(() => boxPlotOption(palette, groupLabels(benchmark)), [palette, benchmark]);

  return (
    <ChartFrame
      title="Latency Distribution"
      description="실행별 지연 시간의 분포(p50 / p95)입니다. 단일 평균은 꼬리를 감추므로 분포로 표시합니다."
      footnote="지연은 실행 환경(하드웨어·네트워크·API 할당량)에 민감합니다. 환경이 기록되지 않은 실행은 비교하지 않습니다."
    >
      <EChart option={option} ariaLabel="Latency distribution by group — no measured runs" />
      <PendingOverlay />
    </ChartFrame>
  );
}

export function ParetoChart({ benchmark }: { benchmark: BenchmarkDataset }) {
  const palette = useChartPalette();
  const points = useMemo(
    () =>
      benchmark.pareto.flatMap((point) =>
        typeof point.quality === 'number' && typeof point.costUsd === 'number'
          ? [{ name: `${point.runId} · ${point.groupId}`, x: point.quality, y: point.costUsd }]
          : [],
      ),
    [benchmark],
  );
  const option = useMemo(
    () => scatterOption(palette, { xName: 'Quality (0–100)', yName: 'Cost (USD)', xMax: 100, points }),
    [palette, points],
  );

  return (
    <ChartFrame
      title="Pareto Frontier"
      description="품질을 낮추지 않고 비용을 줄일 수 없는 실행의 경계입니다. Frontier 여부는 데이터에 명시된 값만 사용합니다."
      footnote="점이 3개 미만이면 Frontier를 그리지 않습니다."
    >
      <EChart option={option} ariaLabel="Pareto frontier — no measured runs" />
      {points.length === 0 && <PendingOverlay />}
    </ChartFrame>
  );
}
