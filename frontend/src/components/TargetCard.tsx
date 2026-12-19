import type { DashboardData } from "@/lib/types";
import { bdt, num, usc } from "@/lib/format";

const LABEL = { daily: "Daily", weekly: "Weekly", monthly: "Monthly" } as const;

export default function TargetCard({ d }: { d: DashboardData }) {
  const pct = Math.max(0, Math.min(100, d.achieved_pct));
  const hit = d.surplus_usc > 0 || d.achieved_pct >= 100;

  return (
    <section className="panel p-4" aria-label="Target and gap">
      <div className="flex items-baseline justify-between">
        <h2 className="text-sm font-medium text-ink-300">{LABEL[d.period]} target</h2>
        <span className={`font-mono text-sm ${hit ? "text-gain" : "text-ink-300"}`}>
          {num(d.achieved_pct, 1)}% achieved
        </span>
      </div>

      <div className="mt-3 h-4 overflow-hidden rounded-full bg-ink-700" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
        <div className={`h-full rounded-full ${hit ? "bg-gain" : "bg-warn"}`} style={{ width: `${pct}%` }} />
      </div>

      <dl className="mt-4 grid grid-cols-2 gap-3">
        <div>
          <dt className="text-xs text-ink-400">Earned</dt>
          <dd className={`font-mono text-lg ${d.net_profit_usc >= 0 ? "text-gain" : "text-loss"}`}>{usc(d.net_profit_usc)}</dd>
          <dd className="font-mono text-sm text-ink-300">{bdt(d.net_profit_bdt)}</dd>
        </div>
        <div>
          <dt className="text-xs text-ink-400">Target</dt>
          <dd className="font-mono text-lg">{usc(d.period_target_usc)}</dd>
          <dd className="font-mono text-sm text-ink-300">{bdt(d.period_target_bdt)}</dd>
        </div>
      </dl>

      <div className={`mt-4 rounded-lg border px-3 py-3 ${hit ? "border-gain/60 bg-gain/10" : "border-warn/60 bg-warn/10"}`}>
        {hit ? (
          <>
            <p className="text-xs text-ink-300">Target reached — surplus</p>
            <p className="font-mono text-xl font-bold text-gain">
              {usc(d.surplus_usc)} <span className="text-base font-medium">· {bdt(d.surplus_bdt)}</span>
            </p>
          </>
        ) : (
          <>
            <p className="text-xs text-ink-300">Remaining gap</p>
            <p className="font-mono text-xl font-bold text-warn">
              {usc(d.remaining_gap_usc)} <span className="text-base font-medium">· {bdt(d.remaining_gap_bdt)}</span>
            </p>
          </>
        )}
      </div>
      <p className="mt-3 text-xs text-ink-400">
        Balance {usc(d.current_balance_usc)} · {bdt(d.current_balance_bdt)} at {num(d.usd_to_bdt_rate, 2)} BDT/USD
      </p>
    </section>
  );
}
