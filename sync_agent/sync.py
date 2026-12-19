"""Exness MT5 -> Discipline Tracker sync agent.

Reads open positions and closed deals from the locally running MetaTrader 5 terminal (read-only
investor login), aggregates deals into one row per position, and POSTs them to the backend.
Runs are idempotent: the backend upserts on ticket_id, so you can run this as often as you like.

Usage:
    python sync.py                 # one sync
    python sync.py --loop          # sync every SYNC_INTERVAL_MINUTES
    python sync.py --lookback 365  # override lookback days
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
import MetaTrader5 as mt5
from dotenv import load_dotenv

load_dotenv()

CHUNK_SIZE = 200
EPS = 1e-9


def env(name: str, default: Optional[str] = None, required: bool = False) -> str:
    value = os.getenv(name, default)
    if required and not value:
        sys.exit(f"[ERROR] Missing required setting {name} (see .env.example)")
    return value or ""


def iso_utc(ts: int, offset_hours: float) -> str:
    """MT5 returns broker-server time as an epoch; subtract the server's UTC offset -> real UTC."""
    return datetime.fromtimestamp(ts - offset_hours * 3600, tz=timezone.utc).isoformat()


def connect() -> None:
    kwargs: Dict[str, Any] = dict(
        login=int(env("MT5_LOGIN", required=True)),
        password=env("MT5_PASSWORD", required=True),
        server=env("MT5_SERVER", required=True),
    )
    path = env("MT5_PATH")
    ok = mt5.initialize(path, **kwargs) if path else mt5.initialize(**kwargs)
    if not ok:
        sys.exit(f"[ERROR] MT5 initialize failed: {mt5.last_error()}")
    info = mt5.account_info()
    if info is None:
        sys.exit(f"[ERROR] Could not read account info: {mt5.last_error()}")
    print(f"Connected: login={info.login} server={info.server} currency={info.currency} balance={info.balance}")
    if str(info.currency).upper() != "USC":
        print(f"[WARN] Account currency is {info.currency}, not USC. Values will be stored as-is.")


def _wavg(items: List[Any], field: str) -> float:
    vol = sum(d.volume for d in items)
    if vol <= EPS:
        return float(getattr(items[0], field)) if items else 0.0
    return sum(getattr(d, field) * d.volume for d in items) / vol


def _first_positive(values: List[float]) -> float:
    for v in values:
        if v and v > 0:
            return float(v)
    return 0.0


def build_trade(pid: int, deals: List[Any], pos: Optional[Any], offset: float) -> Optional[Dict[str, Any]]:
    ins = sorted((d for d in deals if d.entry == mt5.DEAL_ENTRY_IN), key=lambda d: d.time)
    outs = sorted(
        (d for d in deals if d.entry in (mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_OUT_BY, mt5.DEAL_ENTRY_INOUT)),
        key=lambda d: d.time,
    )
    if not ins and pos is None:
        return None  # cannot determine the entry of a closed position
    if pos is None and not outs:
        return None

    if ins:
        is_buy = ins[0].type == mt5.DEAL_TYPE_BUY
        symbol = ins[0].symbol
        volume = sum(d.volume for d in ins)
        open_time = ins[0].time
        open_price = _wavg(ins, "price")
    else:
        is_buy = pos.type == mt5.POSITION_TYPE_BUY
        symbol, volume, open_time, open_price = pos.symbol, pos.volume, pos.time, pos.price_open

    sl = _first_positive([d.sl for d in ins] + ([pos.sl] if pos else []) + [d.sl for d in reversed(outs)])
    tp = _first_positive([d.tp for d in ins] + ([pos.tp] if pos else []) + [d.tp for d in reversed(outs)])

    profit = sum(d.profit for d in deals)
    swap = sum(d.swap for d in deals)
    commission = sum(d.commission + getattr(d, "fee", 0.0) for d in deals)
    if pos is not None:
        profit += pos.profit
        swap += pos.swap

    trade: Dict[str, Any] = {
        "ticket_id": int(pid),
        "position_id": int(pid),
        "symbol": symbol,
        "order_type": "BUY" if is_buy else "SELL",
        "volume": round(float(volume), 4),
        "open_time": iso_utc(open_time, offset),
        "open_price": round(float(open_price), 6),
        "sl_price": round(sl, 6),
        "tp_price": round(tp, 6),
        "profit_usc": round(float(profit), 6),
        "swap_usc": round(float(swap), 6),
        "commission_usc": round(float(commission), 6),
        "net_profit_usc": round(float(profit + swap + commission), 6),
    }
    if pos is not None:
        trade.update(status="OPEN", close_time=None, close_price=None)
    else:
        trade.update(
            status="CLOSED",
            close_time=iso_utc(outs[-1].time, offset),
            close_price=round(_wavg(outs, "price"), 6),
        )
    return trade


def collect_trades(lookback_days: int, offset: float) -> List[Dict[str, Any]]:
    now = datetime.now(timezone.utc)
    deals = mt5.history_deals_get(now - timedelta(days=lookback_days), now + timedelta(days=2))
    if deals is None:
        raise RuntimeError(f"history_deals_get failed: {mt5.last_error()}")
    positions = mt5.positions_get()
    open_map = {p.identifier: p for p in (positions or ())}

    by_pos: Dict[int, List[Any]] = defaultdict(list)
    for d in deals:
        if d.type in (mt5.DEAL_TYPE_BUY, mt5.DEAL_TYPE_SELL) and d.position_id:
            by_pos[d.position_id].append(d)
    for pid in open_map:
        by_pos.setdefault(pid, [])

    trades: List[Dict[str, Any]] = []
    for pid, pdeals in by_pos.items():
        # position opened before the lookback window: fetch its full deal list
        if not any(d.entry == mt5.DEAL_ENTRY_IN for d in pdeals):
            full = mt5.history_deals_get(position=pid)
            if full:
                pdeals = [d for d in full if d.type in (mt5.DEAL_TYPE_BUY, mt5.DEAL_TYPE_SELL)]
        t = build_trade(pid, pdeals, open_map.get(pid), offset)
        if t:
            trades.append(t)
    return trades


def post_trades(trades: List[Dict[str, Any]]) -> int:
    url = env("BACKEND_SYNC_URL", required=True).rstrip("/") + "/api/v1/sync"
    headers = {"X-API-Key": env("BACKEND_API_KEY", required=True), "Content-Type": "application/json"}
    total = 0
    with httpx.Client(timeout=120.0) as client:
        for i in range(0, len(trades), CHUNK_SIZE):
            chunk = trades[i:i + CHUNK_SIZE]
            for attempt in range(1, 4):  # Render free tier may need a cold start
                try:
                    resp = client.post(url, json={"trades": chunk}, headers=headers)
                    resp.raise_for_status()
                    total += int(resp.json().get("upserted", 0))
                    break
                except (httpx.HTTPError, ValueError) as exc:
                    if attempt == 3:
                        raise RuntimeError(f"Upload failed after 3 attempts: {exc}") from exc
                    print(f"  retry {attempt} ({exc})")
                    time.sleep(5 * attempt)
    return total


def run_once(lookback_days: int, offset: float) -> None:
    trades = collect_trades(lookback_days, offset)
    open_count = sum(1 for t in trades if t["status"] == "OPEN")
    print(f"Collected {len(trades)} positions ({open_count} open, {len(trades) - open_count} closed).")
    if not trades:
        print("Nothing to upload.")
        return
    print(f"Synced {post_trades(trades)} positions to backend.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Exness MT5 history to the Discipline Tracker backend")
    parser.add_argument("--loop", action="store_true", help="keep running and sync every SYNC_INTERVAL_MINUTES")
    parser.add_argument("--lookback", type=int, default=int(env("SYNC_LOOKBACK_DAYS", "90")), help="days of history")
    args = parser.parse_args()
    offset = float(env("MT5_SERVER_UTC_OFFSET_HOURS", "0"))

    connect()
    try:
        if not args.loop:
            run_once(args.lookback, offset)
            return 0
        interval = max(int(env("SYNC_INTERVAL_MINUTES", "5")), 1)
        while True:
            try:
                run_once(args.lookback, offset)
            except Exception as exc:  # keep the loop alive on transient errors
                print(f"[ERROR] {exc}")
            print(f"Next sync in {interval} min (Ctrl+C to stop)")
            time.sleep(interval * 60)
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f"[ERROR] {exc}")
        return 1
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    sys.exit(main())
