import type { DashboardData } from "@/lib/types";
import { bdt, num, signed, tone, usc } from "@/lib/format";

function Tile({ label, value, sub, valueClass = "" }: { label: string; value: string; sub?: string; valueClass?: string }) {
  return (
    <div className="panel px-3 py-3">
      <p className="text-xs text-ink-400">{label}</p>
      <p className={`mt-1 font-mono text-xl font-semibold ${valueClass}`}>{value}</p>
      {sub ? <p className="font-mono text-xs text-ink-300">{sub}</p> : null}
    </div>
  );
}

export default function KpiGrid({ d }: { d: DashboardData }) {
  return (
    <section aria-label="Key numbers" className="grid grid-cols-2 gap-3 md:grid-cols-4">
      <Tile label="Total opened" value={String(d.total_opened_trades)} sub={`${d.active_open_trades} open right now`} />
      <Tile
        label="Total closed"
        value={String(d.total_closed_trades)}
        sub={`${d.winning_trades}W · ${d.losing_trades}L · ${d.breakeven_trades}BE`}
      />
      <Tile
        label="Net P&L"
        value={`${signed(d.net_profit_usc)} USC`}
        sub={`${d.net_profit_bdt < 0 ? "-" : ""}${bdt(Math.abs(d.net_profit_bdt))}`}
        valueClass={tone(d.net_profit_usc)}
      />
      <Tile label="Win rate" value={`${num(d.win_rate_pct, 1)}%`} sub={`avg win ${num(d.avg_win_usc)} · avg loss ${num(d.avg_loss_usc)}`} />
      <Tile
        label="Profit factor"
        value={d.profit_factor === null ? (d.gross_profit_usc > 0 ? "∞" : "—") : num(d.profit_factor)}
        sub={`+${num(d.gross_profit_usc)} / ${num(d.gross_loss_usc)}`}
      />
      <Tile
        label="Avg realized RRR"
        value={d.avg_realized_rrr === null ? "—" : `${num(d.avg_realized_rrr)}R`}
        sub={`target ${d.target_rrr}R`}
        valueClass={d.avg_realized_rrr !== null && d.avg_realized_rrr >= d.target_rrr ? "text-gain" : ""}
      />
      <Tile label="Best trade" value={`${signed(d.best_trade_usc)}`} sub="USC" valueClass={tone(d.best_trade_usc)} />
      <Tile label="Worst trade" value={`${signed(d.worst_trade_usc)}`} sub="USC" valueClass={tone(d.worst_trade_usc)} />
    </section>
  );
}
