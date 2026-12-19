import type { DashboardData } from "@/lib/types";

function color(score: number) {
  if (score >= 80) return "#2dd4a0";
  if (score >= 60) return "#f5b942";
  return "#ff6b6b";
}

export default function DisciplineCard({ d }: { d: DashboardData }) {
  const score = Math.max(0, Math.min(100, d.discipline_score));
  const R = 54;
  const C = 2 * Math.PI * R;
  const c = color(score);

  const rules: { key: string; label: string }[] = [
    { key: "daily_loss_limit", label: `Daily loss within ${d.max_daily_loss_usc.toFixed(0)} USC` },
    { key: "max_losses", label: `Max ${d.max_daily_losses} losing trades a day` },
    { key: "stop_loss", label: "Stop Loss on every trade" },
    { key: "rrr_discipline", label: `Winners held toward ${d.target_rrr}R` },
    { key: "pair_focus", label: `Max ${d.max_daily_pairs} pairs a day` },
  ];

  return (
    <section className="panel p-4" aria-label="Discipline score">
      <h2 className="text-sm font-medium text-ink-300">Discipline score</h2>
      <div className="mt-3 flex items-center gap-5">
        <div className="relative h-32 w-32 shrink-0">
          <svg viewBox="0 0 128 128" className="h-full w-full -rotate-90">
            <circle cx="64" cy="64" r={R} fill="none" stroke="#1e2837" strokeWidth="12" />
            <circle
              cx="64"
              cy="64"
              r={R}
              fill="none"
              stroke={c}
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={C}
              strokeDashoffset={C * (1 - score / 100)}
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="font-mono text-3xl font-bold" style={{ color: c }}>
              {score.toFixed(0)}%
            </span>
          </div>
        </div>
        <ul className="min-w-0 flex-1 space-y-2">
          {rules.map((r) => {
            const v = d.rule_scores[r.key] ?? 100;
            return (
              <li key={r.key}>
                <div className="flex justify-between gap-2 text-xs text-ink-300">
                  <span className="truncate">{r.label}</span>
                  <span className="font-mono" style={{ color: color(v) }}>
                    {v.toFixed(0)}%
                  </span>
                </div>
                <div className="mt-1 h-1.5 rounded-full bg-ink-700">
                  <div className="h-full rounded-full" style={{ width: `${v}%`, background: color(v) }} />
                </div>
              </li>
            );
          })}
        </ul>
      </div>

      <div className="mt-4 border-t border-ink-700 pt-3">
        <h3 className="text-sm font-medium text-ink-300">
          Violations <span className="font-mono text-ink-400">({d.violations.length})</span>
        </h3>
        {d.violations.length === 0 ? (
          <p className="mt-2 text-sm text-gain">No rule breaks in this period.</p>
        ) : (
          <ul className="mt-2 max-h-48 space-y-1.5 overflow-y-auto pr-1">
            {d.violations.map((v, i) => (
              <li key={`${v.date}-${v.rule}-${v.ticket_id ?? "day"}-${i}`} className="flex gap-2 text-sm">
                <span
                  className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                    v.severity === "high" ? "bg-loss" : v.severity === "medium" ? "bg-warn" : "bg-ink-400"
                  }`}
                />
                <span>
                  <span className="font-mono text-xs text-ink-400">{v.date.slice(5)}</span> {v.message}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
