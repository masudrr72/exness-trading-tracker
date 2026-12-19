"""Pure calculation engine: per-trade checks, discipline scoring and dashboard metrics.

Everything here is side-effect free (no DB access) so it can be unit tested with plain objects.
All day/week/month boundaries use Asia/Dhaka (UTC+6).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

DHAKA = ZoneInfo("Asia/Dhaka")
PREMATURE_EXIT_RRR = 1.5  # winners closed below this R multiple are flagged as fear-based exits
EPS = 1e-9


def _f(x: Any) -> float:
    return float(x) if x is not None else 0.0


# --------------------------------------------------------------- per trade
def compute_realized_rrr(
    order_type: str, open_price: float, close_price: Optional[float], sl_price: float
) -> Optional[float]:
    """Realised reward:risk in R multiples, using the stop-loss distance as 1R."""
    if close_price is None or not sl_price or sl_price <= 0:
        return None
    risk = abs(open_price - sl_price)
    if risk <= EPS:
        return None
    move = (close_price - open_price) if order_type == "BUY" else (open_price - close_price)
    return round(move / risk, 2)


def evaluate_trade(
    order_type: str,
    open_price: float,
    close_price: Optional[float],
    sl_price: float,
    net_profit: float,
    status: str,
) -> Tuple[bool, Optional[float], List[str]]:
    """Return (has_sl, realized_rrr, violation_reasons) for a single trade."""
    has_sl = bool(sl_price and sl_price > 0)
    rrr = compute_realized_rrr(order_type, open_price, close_price, sl_price) if status == "CLOSED" else None
    reasons: List[str] = []
    if not has_sl:
        reasons.append("No Stop Loss set")
    if status == "CLOSED" and net_profit > 0 and rrr is not None and rrr < PREMATURE_EXIT_RRR:
        reasons.append(f"Premature exit ({rrr:.2f}R, below {PREMATURE_EXIT_RRR:g}R)")
    return has_sl, rrr, reasons


# ------------------------------------------------------------------ period
def period_bounds(period: str, anchor: date) -> Tuple[date, date, datetime, datetime]:
    """Return (start_date, end_date_exclusive, start_dt, end_dt) in Asia/Dhaka."""
    if period == "daily":
        s, e = anchor, anchor + timedelta(days=1)
    elif period == "weekly":
        s = anchor - timedelta(days=anchor.weekday())  # Monday
        e = s + timedelta(days=7)
    elif period == "monthly":
        s = anchor.replace(day=1)
        e = date(s.year + 1, 1, 1) if s.month == 12 else date(s.year, s.month + 1, 1)
    else:
        raise ValueError(f"Unknown period: {period}")
    return (
        s,
        e,
        datetime.combine(s, time.min, tzinfo=DHAKA),
        datetime.combine(e, time.min, tzinfo=DHAKA),
    )


def _day_of(t: Any) -> date:
    ref = t.close_time if (t.status == "CLOSED" and t.close_time) else t.open_time
    return ref.astimezone(DHAKA).date()


# --------------------------------------------------------------- dashboard
def compute_dashboard(
    *,
    period: str,
    anchor: date,
    settings: Any,
    trades: List[Any],
    closed_net_before_period: float,
    total_closed_net: float,
    active_open_count: int,
    today_closed: List[Any],
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    now = (now or datetime.now(DHAKA)).astimezone(DHAKA)
    today = now.date()
    rate = _f(settings.usd_to_bdt_rate) or 1.0
    start_balance = _f(settings.starting_balance_usc)
    max_losses = int(settings.max_daily_losses)
    max_pairs = int(settings.max_daily_pairs)
    target_rrr = _f(settings.target_rrr)
    loss_limit = start_balance * _f(settings.max_daily_loss_pct) / 100.0
    risk_per_trade = start_balance * _f(settings.risk_per_trade_pct) / 100.0

    start_d, end_d, start, end = period_bounds(period, anchor)

    def to_bdt(usc: float) -> float:
        return usc / 100.0 * rate

    def net(t: Any) -> float:
        return _f(t.net_profit_usc)

    # per-trade evaluation (recomputed so edits to rules / old rows stay consistent)
    ev: Dict[int, Tuple[bool, Optional[float], List[str]]] = {}
    for t in trades:
        ev[t.ticket_id] = evaluate_trade(
            t.order_type, _f(t.open_price),
            None if t.close_price is None else _f(t.close_price),
            _f(t.sl_price), net(t), t.status,
        )

    closed = sorted(
        (t for t in trades if t.status == "CLOSED" and t.close_time and start <= t.close_time < end),
        key=lambda t: t.close_time,
    )
    opened = [t for t in trades if start <= t.open_time < end]
    open_positions = [t for t in trades if t.status == "OPEN" and t.open_time < end]
    open_in_period = [t for t in open_positions if t.open_time >= start]

    nets = [net(t) for t in closed]
    wins = [n for n in nets if n > EPS]
    losses = [n for n in nets if n < -EPS]
    breakeven = len(nets) - len(wins) - len(losses)
    gross_profit = sum(wins)
    gross_loss = sum(losses)
    net_profit = sum(nets)
    rrrs = [ev[t.ticket_id][1] for t in closed if ev[t.ticket_id][1] is not None]

    # targets
    monthly_target_usc = _f(settings.monthly_target_bdt) / rate * 100.0
    if period == "daily":
        period_target_usc = monthly_target_usc / max(int(settings.trading_days_per_month), 1)
    elif period == "weekly":
        period_target_usc = monthly_target_usc / max(_f(settings.weeks_per_month), 0.01)
    else:
        period_target_usc = monthly_target_usc
    achieved_pct = (net_profit / period_target_usc * 100.0) if period_target_usc > 0 else 0.0
    gap_usc = max(period_target_usc - net_profit, 0.0)
    surplus_usc = max(net_profit - period_target_usc, 0.0)

    # ---------------------------------------------------- discipline engine
    by_day: Dict[date, List[Any]] = defaultdict(list)
    for t in closed + open_in_period:
        by_day[_day_of(t)].append(t)

    violations: List[Dict[str, Any]] = []
    violating_days: set = set()
    extra_reasons: Dict[int, List[str]] = defaultdict(list)
    acc: Dict[str, List[float]] = {k: [] for k in
                                   ("daily_loss_limit", "max_losses", "stop_loss", "rrr_discipline", "pair_focus")}
    day_scores: List[float] = []

    for day in sorted(by_day):
        ts = by_day[day]
        ds = day.isoformat()
        closed_ts = sorted((t for t in ts if t.status == "CLOSED"), key=lambda t: t.close_time)
        day_net = sum(net(t) for t in closed_ts)
        loss_count = sum(1 for t in closed_ts if net(t) < -EPS)
        symbols = {t.symbol for t in ts}

        r1 = 1.0 if -day_net <= loss_limit + EPS else 0.0
        if not r1:
            violations.append(dict(date=ds, rule="daily_loss_limit", severity="high", ticket_id=None,
                                   message=f"Daily loss {abs(day_net):.2f} USC exceeded the {loss_limit:.2f} USC limit"))
        r2 = 1.0 if loss_count <= max_losses else 0.0
        if not r2:
            violations.append(dict(date=ds, rule="max_losses", severity="high", ticket_id=None,
                                   message=f"{loss_count} losing trades in one day (max {max_losses})"))
            seen = 0
            for t in closed_ts:
                if net(t) < -EPS:
                    seen += 1
                    if seen > max_losses:
                        extra_reasons[t.ticket_id].append("Traded after the daily loss-count limit")
        with_sl = sum(1 for t in ts if ev[t.ticket_id][0])
        r3 = with_sl / len(ts)
        for t in ts:
            if not ev[t.ticket_id][0]:
                violations.append(dict(date=ds, rule="stop_loss", severity="high", ticket_id=t.ticket_id,
                                       message=f"{t.symbol} #{t.ticket_id} had no Stop Loss"))
        winners = [t for t in closed_ts if net(t) > EPS and ev[t.ticket_id][1] is not None]
        bad_exit = [t for t in winners if ev[t.ticket_id][1] < PREMATURE_EXIT_RRR]
        r4 = (len(winners) - len(bad_exit)) / len(winners) if winners else 1.0
        for t in bad_exit:
            violations.append(dict(date=ds, rule="rrr_discipline", severity="medium", ticket_id=t.ticket_id,
                                   message=(f"{t.symbol} #{t.ticket_id} closed at {ev[t.ticket_id][1]:.2f}R "
                                            f"(target {target_rrr:g}R)")))
        r5 = 1.0 if len(symbols) <= max_pairs else 0.0
        if not r5:
            violations.append(dict(date=ds, rule="pair_focus", severity="low", ticket_id=None,
                                   message=f"{len(symbols)} pairs traded in one day (max {max_pairs})"))

        for key, val in zip(acc, (r1, r2, r3, r4, r5)):
            acc[key].append(val)
        day_scores.append((r1 + r2 + r3 + r4 + r5) / 5.0)
        if min(r1, r2, r3, r4, r5) < 1.0:
            violating_days.add(day)

    discipline_score = round(sum(day_scores) / len(day_scores) * 100.0, 1) if day_scores else 100.0
    rule_scores = {k: round(sum(v) / len(v) * 100.0, 1) if v else 100.0 for k, v in acc.items()}

    # ------------------------------------------------------ today's breaker
    today_losses = sum(1 for t in today_closed if net(t) < -EPS)
    today_net = sum(net(t) for t in today_closed)
    reasons: List[str] = []
    if today_losses >= max_losses:
        reasons.append(f"{today_losses} Daily Losses Reached")
    if today_net <= -loss_limit + EPS and loss_limit > 0:
        reasons.append(f"DAILY {_f(settings.max_daily_loss_pct):g}% LOSS LIMIT HIT")
    locked = bool(reasons)
    lock_message = ("STOP TRADING TODAY: " + " + ".join(reasons)) if locked else None

    # ---------------------------------------------------------- series/logs
    balance_before = start_balance + closed_net_before_period
    points = [{"time": start, "equity_usc": round(balance_before, 2)}]
    run = balance_before
    for t in closed:
        run += net(t)
        points.append({"time": t.close_time, "equity_usc": round(run, 2)})
    end_point = min(now, end)
    if end_point > points[-1]["time"]:
        points.append({"time": end_point, "equity_usc": round(run, 2)})

    day_net_map: Dict[date, float] = defaultdict(float)
    day_cnt: Dict[date, int] = defaultdict(int)
    for t in closed:
        d = t.close_time.astimezone(DHAKA).date()
        day_net_map[d] += net(t)
        day_cnt[d] += 1
    daily_series: List[Dict[str, Any]] = []
    cur, last = start_d, min(end_d - timedelta(days=1), today)
    while cur <= last:
        daily_series.append(dict(date=cur.isoformat(), net_usc=round(day_net_map.get(cur, 0.0), 2),
                                 compliant=cur not in violating_days, trades=day_cnt.get(cur, 0)))
        cur += timedelta(days=1)

    seen_tickets = set()
    display: List[Any] = []
    for t in closed + opened + open_positions:
        if t.ticket_id not in seen_tickets:
            seen_tickets.add(t.ticket_id)
            display.append(t)
    display.sort(key=lambda t: (t.close_time or t.open_time), reverse=True)
    trade_rows = []
    for t in display:
        has_sl, rrr, rs = ev[t.ticket_id]
        all_reasons = rs + extra_reasons.get(t.ticket_id, [])
        trade_rows.append(dict(
            ticket_id=t.ticket_id, position_id=t.position_id, symbol=t.symbol, order_type=t.order_type,
            volume=_f(t.volume), open_time=t.open_time, close_time=t.close_time,
            open_price=_f(t.open_price), close_price=None if t.close_price is None else _f(t.close_price),
            sl_price=_f(t.sl_price), tp_price=_f(t.tp_price), profit_usc=_f(t.profit_usc),
            swap_usc=_f(t.swap_usc), commission_usc=_f(t.commission_usc),
            net_profit_usc=round(net(t), 2), net_profit_bdt=round(to_bdt(net(t)), 2), status=t.status,
            realized_rrr=rrr, has_sl=has_sl, is_compliant=not all_reasons, violation_reasons=all_reasons,
        ))

    current_balance = start_balance + total_closed_net
    return dict(
        period=period, date=anchor.isoformat(), range_start=start_d.isoformat(),
        range_end=(end_d - timedelta(days=1)).isoformat(), usd_to_bdt_rate=rate,
        total_opened_trades=len(opened), total_closed_trades=len(closed), active_open_trades=int(active_open_count),
        winning_trades=len(wins), losing_trades=len(losses), breakeven_trades=breakeven,
        win_rate_pct=round(len(wins) / len(closed) * 100.0, 1) if closed else 0.0,
        gross_profit_usc=round(gross_profit, 2), gross_loss_usc=round(gross_loss, 2),
        net_profit_usc=round(net_profit, 2), net_profit_bdt=round(to_bdt(net_profit), 2),
        current_balance_usc=round(current_balance, 2), current_balance_bdt=round(to_bdt(current_balance), 2),
        profit_factor=round(gross_profit / abs(gross_loss), 2) if gross_loss < -EPS else None,
        avg_win_usc=round(gross_profit / len(wins), 2) if wins else 0.0,
        avg_loss_usc=round(gross_loss / len(losses), 2) if losses else 0.0,
        avg_realized_rrr=round(sum(rrrs) / len(rrrs), 2) if rrrs else None,
        best_trade_usc=round(max(nets), 2) if nets else 0.0,
        worst_trade_usc=round(min(nets), 2) if nets else 0.0,
        period_target_usc=round(period_target_usc, 2), period_target_bdt=round(to_bdt(period_target_usc), 2),
        achieved_pct=round(achieved_pct, 1),
        remaining_gap_usc=round(gap_usc, 2), remaining_gap_bdt=round(to_bdt(gap_usc), 2),
        surplus_usc=round(surplus_usc, 2), surplus_bdt=round(to_bdt(surplus_usc), 2),
        discipline_score=discipline_score, rule_scores=rule_scores,
        today_date=today.isoformat(), today_losses_count=today_losses, today_net_pnl_usc=round(today_net, 2),
        is_trading_locked=locked, lock_message=lock_message,
        max_daily_loss_usc=round(loss_limit, 2), risk_per_trade_usc=round(risk_per_trade, 2),
        max_daily_losses=max_losses, max_daily_pairs=max_pairs, target_rrr=target_rrr,
        violations=violations, equity_curve=points, daily_pnl_series=daily_series, trades=trade_rows,
    )
