import type { TradeRow } from "@/lib/types";
import { bdt, dhakaTime, num, price, signed, tone } from "@/lib/format";

function SlTp({ t }: { t: TradeRow }) {
  return (
    <span className="inline-flex gap-1">
      <span className={`rounded px-1.5 py-0.5 text-xs ${t.has_sl ? "bg-ink-700 text-ink-100" : "bg-loss/20 text-loss"}`}>
        {t.has_sl ? `SL ${price(t.sl_price)}` : "NO SL"}
      </span>
      {t.tp_price > 0 ? <span className="rounded bg-ink-700 px-1.5 py-0.5 text-xs">TP {price(t.tp_price)}</span> : null}
    </span>
  );
}

function Compliance({ t }: { t: TradeRow }) {
  if (t.is_compliant) {
    return <span className="rounded bg-gain/15 px-2 py-0.5 text-xs font-medium text-gain">Rules kept</span>;
  }
  return (
    <span className="rounded bg-loss/15 px-2 py-0.5 text-xs font-medium text-loss" title={t.violation_reasons.join("; ")}>
      Rule broken
    </span>
  );
}

function Side({ t }: { t: TradeRow }) {
  return (
    <span className={`rounded px-1.5 py-0.5 text-xs font-semibold ${t.order_type === "BUY" ? "bg-gain/15 text-gain" : "bg-loss/15 text-loss"}`}>
      {t.order_type}
    </span>
  );
}

export default function TradeList({ trades }: { trades: TradeRow[] }) {
  return (
    <section className="panel p-4" aria-label="Trade history">
      <h2 className="text-sm font-medium text-ink-300">
        Trade history <span className="font-mono text-ink-400">({trades.length})</span>
      </h2>

      {trades.length === 0 ? (
        <p className="py-6 text-center text-sm text-ink-300">No trades in this period. Run the sync agent or upload an MT5 report.</p>
      ) : (
        <>
          {/* PC table */}
          <div className="mt-3 hidden overflow-x-auto md:block">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="text-xs text-ink-400">
                <tr>
                  <th className="py-2 pr-3 font-medium">Symbol</th>
                  <th className="pr-3 font-medium">Lots</th>
                  <th className="pr-3 font-medium">Opened (Dhaka)</th>
                  <th className="pr-3 font-medium">Closed (Dhaka)</th>
                  <th className="pr-3 font-medium">SL / TP</th>
                  <th className="pr-3 text-right font-medium">RRR</th>
                  <th className="pr-3 text-right font-medium">Net P&amp;L</th>
                  <th className="font-medium">Rules</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-700">
                {trades.map((t) => (
                  <tr key={t.ticket_id}>
                    <td className="py-2 pr-3">
                      <span className="mr-2 font-semibold">{t.symbol}</span>
                      <Side t={t} />
                    </td>
                    <td className="pr-3 font-mono">{num(t.volume)}</td>
                    <td className="pr-3 font-mono text-ink-300">{dhakaTime(t.open_time)}</td>
                    <td className="pr-3 font-mono text-ink-300">{t.status === "OPEN" ? "OPEN" : dhakaTime(t.close_time)}</td>
                    <td className="pr-3"><SlTp t={t} /></td>
                    <td className="pr-3 text-right font-mono">{t.realized_rrr === null ? "—" : `${num(t.realized_rrr)}R`}</td>
                    <td className={`pr-3 text-right font-mono ${tone(t.net_profit_usc)}`}>
                      {signed(t.net_profit_usc)} USC
                      <span className="block text-xs text-ink-300">{bdt(t.net_profit_bdt)}</span>
                    </td>
                    <td><Compliance t={t} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile cards */}
          <ul className="mt-3 space-y-2 md:hidden">
            {trades.map((t) => (
              <li key={t.ticket_id} className="rounded-lg border border-ink-700 bg-ink-800 p-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold">{t.symbol}</span>
                    <Side t={t} />
                    <span className="font-mono text-xs text-ink-300">{num(t.volume)} lot</span>
                  </div>
                  <div className={`text-right font-mono ${tone(t.net_profit_usc)}`}>
                    <div className="font-semibold">{signed(t.net_profit_usc)} USC</div>
                    <div className="text-xs text-ink-300">{bdt(t.net_profit_bdt)}</div>
                  </div>
                </div>
                <p className="mt-2 font-mono text-xs text-ink-300">
                  {dhakaTime(t.open_time)} → {t.status === "OPEN" ? "OPEN" : dhakaTime(t.close_time)}
                </p>
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <SlTp t={t} />
                  <span className="font-mono text-xs">{t.realized_rrr === null ? "RRR —" : `RRR ${num(t.realized_rrr)}R`}</span>
                  <Compliance t={t} />
                </div>
                {t.violation_reasons.length > 0 ? (
                  <p className="mt-2 text-xs text-loss">{t.violation_reasons.join(" · ")}</p>
                ) : null}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
