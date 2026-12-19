"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, getDashboard } from "@/lib/api";
import type { DashboardData, Period } from "@/lib/types";
import { todayDhaka } from "@/lib/format";
import CircuitBreaker from "./CircuitBreaker";
import DisciplineCard from "./DisciplineCard";
import TargetCard from "./TargetCard";
import KpiGrid from "./KpiGrid";
import Charts from "./Charts";
import TradeList from "./TradeList";
import SettingsModal from "./SettingsModal";
import UploadModal from "./UploadModal";

const PERIODS: { id: Period; label: string }[] = [
  { id: "daily", label: "Daily" },
  { id: "weekly", label: "Weekly" },
  { id: "monthly", label: "Monthly" },
];

export default function Dashboard({ apiKey, onLogout }: { apiKey: string; onLogout: () => void }) {
  const [period, setPeriod] = useState<Period>("daily");
  const [date, setDate] = useState("");
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState<"settings" | "upload" | null>(null);
  const requestId = useRef(0);

  useEffect(() => {
    setDate(todayDhaka());
  }, []);

  const load = useCallback(async () => {
    if (!date) return;
    const id = ++requestId.current;
    setLoading(true);
    try {
      const d = await getDashboard(apiKey, period, date);
      if (id !== requestId.current) return;
      setData(d);
      setError(null);
    } catch (e) {
      if (id !== requestId.current) return;
      if (e instanceof ApiError && e.status === 401) {
        onLogout();
        return;
      }
      setError(e instanceof Error ? e.message : "Could not load the dashboard");
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, [apiKey, period, date, onLogout]);

  useEffect(() => {
    load();
    const timer = setInterval(load, 60_000);
    return () => clearInterval(timer);
  }, [load]);

  return (
    <div className="mx-auto max-w-6xl px-3 pb-10 sm:px-5">
      <header className="sticky top-0 z-40 -mx-3 border-b border-ink-700 bg-ink-950/95 px-3 pb-3 pt-[max(0.75rem,env(safe-area-inset-top))] backdrop-blur sm:-mx-5 sm:px-5">
        <div className="flex items-center justify-between gap-2">
          <h1 className="text-base font-semibold sm:text-lg">Discipline Tracker</h1>
          <div className="flex items-center gap-2">
            <button className="btn" onClick={() => setModal("upload")}>
              Upload MT5 report
            </button>
            <button className="btn px-3" onClick={() => setModal("settings")} aria-label="Settings" title="Settings">
              ⚙
            </button>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <div role="tablist" aria-label="Period" className="flex rounded-lg border border-ink-600 p-0.5">
            {PERIODS.map((p) => (
              <button
                key={p.id}
                role="tab"
                aria-selected={period === p.id}
                onClick={() => setPeriod(p.id)}
                className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                  period === p.id ? "bg-gain text-ink-950" : "text-ink-300 hover:text-ink-100"
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>
          <input
            type="date"
            aria-label="Date"
            className="field w-auto"
            value={date}
            onChange={(e) => e.target.value && setDate(e.target.value)}
          />
          <button className="btn" onClick={load} disabled={loading}>
            {loading ? "Refreshing…" : "Refresh"}
          </button>
          {data ? (
            <span className="font-mono text-xs text-ink-400">
              {data.range_start === data.range_end ? data.range_start : `${data.range_start} → ${data.range_end}`} · Dhaka time
            </span>
          ) : null}
        </div>
      </header>

      <main className="mt-4 space-y-3">
        {error ? (
          <div role="alert" className="rounded-xl border border-loss/60 bg-loss/10 px-4 py-3 text-sm text-loss">
            {error}
          </div>
        ) : null}

        {!data && !error ? <p className="py-10 text-center text-ink-300">Loading your account…</p> : null}

        {data ? (
          <>
            <CircuitBreaker d={data} />
            <div className="grid gap-3 lg:grid-cols-2">
              <DisciplineCard d={data} />
              <TargetCard d={data} />
            </div>
            <KpiGrid d={data} />
            <Charts d={data} />
            <TradeList trades={data.trades} />
          </>
        ) : null}
      </main>

      {modal === "settings" ? (
        <SettingsModal apiKey={apiKey} onClose={() => setModal(null)} onSaved={load} onLogout={onLogout} />
      ) : null}
      {modal === "upload" ? <UploadModal apiKey={apiKey} onClose={() => setModal(null)} onUploaded={load} /> : null}
    </div>
  );
}
