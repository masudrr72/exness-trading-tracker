"use client";

import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { DashboardData } from "@/lib/types";
import { dhakaDay, dhakaTime, num, shortDate } from "@/lib/format";

const tooltipStyle = {
  background: "#0d131c",
  border: "1px solid #2b384b",
  borderRadius: 8,
  color: "#e4eaf2",
  fontSize: 12,
};

export default function Charts({ d }: { d: DashboardData }) {
  const equity = d.equity_curve.map((p) => ({ t: new Date(p.time).getTime(), v: p.equity_usc }));
  const daily = d.daily_pnl_series.map((p) => ({ ...p, label: shortDate(p.date) }));
  const lows = equity.map((p) => p.v);
  const lo = lows.length ? Math.min(...lows) : 0;
  const hi = lows.length ? Math.max(...lows) : 0;
  const pad = Math.max((hi - lo) * 0.15, 1);

  return (
    <section className="grid gap-3 lg:grid-cols-2" aria-label="Charts">
      <div className="panel p-4">
        <h2 className="text-sm font-medium text-ink-300">Equity curve (USC)</h2>
        <div className="mt-3 h-56">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={equity} margin={{ top: 5, right: 8, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="eq" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#2dd4a0" stopOpacity={0.45} />
                  <stop offset="100%" stopColor="#2dd4a0" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#1e2837" vertical={false} />
              <XAxis
                dataKey="t"
                type="number"
                scale="time"
                domain={["dataMin", "dataMax"]}
                tickFormatter={(v) => dhakaDay(Number(v))}
                stroke="#7d8ca3"
                tick={{ fontSize: 11 }}
                minTickGap={40}
              />
              <YAxis
                domain={[lo - pad, hi + pad]}
                tickFormatter={(v) => num(Number(v), 0)}
                stroke="#7d8ca3"
                tick={{ fontSize: 11 }}
                width={52}
              />
              <Tooltip
                contentStyle={tooltipStyle}
                labelFormatter={(v) => dhakaTime(new Date(Number(v)).toISOString())}
                formatter={(v) => [`${num(Number(v))} USC`, "Equity"]}
              />
              <Area type="monotone" dataKey="v" stroke="#2dd4a0" strokeWidth={2} fill="url(#eq)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="panel p-4">
        <h2 className="text-sm font-medium text-ink-300">
          Daily P&amp;L (USC) <span className="text-xs text-ink-400">· amber outline = rule broken that day</span>
        </h2>
        <div className="mt-3 h-56">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={daily} margin={{ top: 5, right: 8, left: 0, bottom: 0 }}>
              <CartesianGrid stroke="#1e2837" vertical={false} />
              <XAxis dataKey="label" stroke="#7d8ca3" tick={{ fontSize: 11 }} minTickGap={12} />
              <YAxis tickFormatter={(v) => num(Number(v), 0)} stroke="#7d8ca3" tick={{ fontSize: 11 }} width={52} />
              <ReferenceLine y={0} stroke="#2b384b" />
              <Tooltip
                contentStyle={tooltipStyle}
                cursor={{ fill: "#1e2837" }}
                formatter={(v) => [`${num(Number(v))} USC`, "Net"]}
                labelFormatter={(l) => `Day ${l}`}
              />
              <Bar dataKey="net_usc" radius={[4, 4, 0, 0]}>
                {daily.map((p) => (
                  <Cell
                    key={p.date}
                    fill={p.net_usc >= 0 ? "#2dd4a0" : "#ff6b6b"}
                    stroke={p.compliant ? "none" : "#f5b942"}
                    strokeWidth={p.compliant ? 0 : 2}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  );
}
