import type { DashboardData } from "@/lib/types";
import { usc } from "@/lib/format";

export default function CircuitBreaker({ d }: { d: DashboardData }) {
  if (d.is_trading_locked) {
    return (
      <div role="alert" className="rounded-xl border-2 border-loss bg-loss/15 px-4 py-4 sm:py-5">
        <p className="text-lg font-bold text-loss sm:text-2xl">{d.lock_message}</p>
        <p className="mt-1 text-sm text-ink-100">
          Today: {d.today_losses_count} losing {d.today_losses_count === 1 ? "trade" : "trades"},{" "}
          {usc(d.today_net_pnl_usc)}. Close the terminal and come back tomorrow.
        </p>
      </div>
    );
  }
  return (
    <div role="status" className="rounded-xl border border-gain/60 bg-gain/10 px-4 py-3">
      <p className="font-semibold text-gain">DISCIPLINE ACTIVE — CLEARED TO TRADE</p>
      <p className="mt-0.5 text-sm text-ink-300">
        Today: {d.today_losses_count}/{d.max_daily_losses} losses, {usc(d.today_net_pnl_usc)} (limit −
        {usc(d.max_daily_loss_usc)}). Risk per trade: {usc(d.risk_per_trade_usc)}.
      </p>
    </div>
  );
}
