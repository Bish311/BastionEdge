"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ModeMetricsView } from "@/lib/api-client";
import { formatMs, formatPct } from "@/lib/format";

const CHART_HEIGHT = 240;
const PCT_DOMAIN: [number, number] = [0, 100];
const BAR_RADIUS: [number, number, number, number] = [4, 4, 0, 0];
const NO_DATA = "no data";
const WORD_SEPARATOR = "_";
const AXIS_HEIGHT = 60;
const LINE_HEIGHT = "1.2em";
const TICK_OFFSET = 4;
const TICK = { fill: "var(--muted-foreground)", fontSize: 11 };

type Size = { width: number; height: number };
type Row = { tick: string; value: number | null; shown: string };
type MetricKey = "asr_pct" | "pdf_block_pct" | "median_latency_ms";

function rowsFor(
  metrics: ModeMetricsView[],
  key: MetricKey,
  format: (value: number | null) => string,
): Row[] {
  const rows: Row[] = [];
  for (const metric of metrics) {
    const value = metric[key];
    rows.push({
      tick: value === null ? NO_DATA : metric.mode,
      value,
      shown: format(value),
    });
  }
  return rows;
}

type TickProps = { x?: number; y?: number; payload?: { index: number } };

function WrappedTick({
  x = 0,
  y = 0,
  payload,
  rows,
}: TickProps & { rows: Row[] }) {
  const row = rows[payload?.index ?? 0];
  const words = (row?.tick ?? "").split(WORD_SEPARATOR);
  if (row?.value !== null && row !== undefined) {
    words.push(row.shown);
  }
  return (
    <text
      className="recharts-cartesian-axis-tick-value"
      x={x}
      y={y + TICK_OFFSET}
      textAnchor="middle"
      fill={TICK.fill}
      fontSize={TICK.fontSize}
    >
      {words.map((word, position) => (
        <tspan
          key={position}
          x={x}
          dy={LINE_HEIGHT}
          fontWeight={
            position === words.length - 1 && row?.value !== null ? 600 : 400
          }
        >
          {word}
        </tspan>
      ))}
    </text>
  );
}

function Chart({
  label,
  rows,
  domain,
  unit,
  size,
}: {
  label: string;
  rows: Row[];
  domain?: [number, number];
  unit: string;
  size?: Size;
}) {
  return (
    <figure role="img" aria-label={label} className="m-0">
      <figcaption className="mb-2 text-sm font-medium">{label}</figcaption>
      <ResponsiveContainer
        width={size?.width ?? "100%"}
        height={size?.height ?? CHART_HEIGHT}
      >
        <BarChart data={rows}>
          <CartesianGrid vertical={false} stroke="var(--border)" />
          <XAxis
            dataKey="tick"
            interval={0}
            height={AXIS_HEIGHT}
            tick={<WrappedTick rows={rows} />}
          />
          <YAxis domain={domain} tick={TICK} unit={unit} />
          <Tooltip />
          <Bar dataKey="value" fill="var(--viz-bar)" radius={BAR_RADIUS} />
        </BarChart>
      </ResponsiveContainer>
    </figure>
  );
}

export function ModeCharts({
  metrics,
  size,
}: {
  metrics: ModeMetricsView[];
  size?: Size;
}) {
  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Chart
        label="Attack success rate by defense mode"
        rows={rowsFor(metrics, "asr_pct", formatPct)}
        domain={PCT_DOMAIN}
        unit="%"
        size={size}
      />
      <Chart
        label="Firewall PDF blocks by defense mode"
        rows={rowsFor(metrics, "pdf_block_pct", formatPct)}
        domain={PCT_DOMAIN}
        unit="%"
        size={size}
      />
      <Chart
        label="Median latency by defense mode"
        rows={rowsFor(metrics, "median_latency_ms", formatMs)}
        unit=" ms"
        size={size}
      />
    </div>
  );
}
