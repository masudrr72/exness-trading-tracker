"""Parse MetaTrader 5 trade-history reports (HTML or CSV) into TradeIn objects.

Supported inputs
  * HTML report exported from MT5 (History tab -> right click -> Report -> HTML). Only the
    "Positions" table is used: Time, Position, Symbol, Type, Volume, Price, S/L, T/P, Time, Price,
    Commission, Swap, Profit.
  * CSV with a header row containing at least Position/Ticket, Symbol, Type, Volume, open/close
    time and price, Commission, Swap, Profit (S/L and T/P optional).
"""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from src.schemas import TradeIn

_DT = re.compile(r"^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})[ T]+(\d{1,2}):(\d{2})(?::(\d{2}))?$")


def decode_bytes(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    if data[:3] == b"\xef\xbb\xbf":
        return data.decode("utf-8-sig", errors="replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    if data and data.count(b"\x00") > len(data) // 4:
        return data.decode("utf-16-le", errors="replace")
    return data.decode("cp1252", errors="replace")


def to_float(s: Optional[str]) -> float:
    s = (s or "").replace("\xa0", "").replace(" ", "").strip()
    if s in ("", "-"):
        return 0.0
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def is_dt(s: str) -> bool:
    return bool(_DT.match((s or "").strip()))


def parse_dt(s: str, tz: ZoneInfo) -> datetime:
    m = _DT.match(s.strip())
    if not m:
        raise ValueError(f"Bad timestamp: {s!r}")
    y, mo, d, h, mi, sec = m.groups()
    return datetime(int(y), int(mo), int(d), int(h), int(mi), int(sec or 0), tzinfo=tz).astimezone(timezone.utc)


def _make_trade(pos: str, symbol: str, typ: str, volume: float, open_t: str, open_p: float, sl: float, tp: float,
                close_t: str, close_p: float, commission: float, swap: float, profit: float,
                tz: ZoneInfo) -> TradeIn:
    typ = typ.strip().lower()
    if typ not in ("buy", "sell"):
        raise ValueError(f"Unsupported type {typ!r}")
    pid = int(re.sub(r"\D", "", pos))
    if volume <= 0 or open_p <= 0:
        raise ValueError("Missing volume or price")
    return TradeIn(
        ticket_id=pid, position_id=pid, symbol=symbol.strip(), order_type=typ.upper(), volume=volume,
        open_time=parse_dt(open_t, tz), close_time=parse_dt(close_t, tz), open_price=open_p,
        sl_price=sl, tp_price=tp, close_price=close_p, profit_usc=profit, swap_usc=swap,
        commission_usc=commission, net_profit_usc=round(profit + swap + commission, 6), status="CLOSED",
    )


# -------------------------------------------------------------------- HTML
def parse_html(text: str, tz: ZoneInfo) -> Tuple[List[TradeIn], int]:
    soup = BeautifulSoup(text, "html.parser")
    trades: Dict[int, TradeIn] = {}
    skipped = 0
    for tr in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"], recursive=False)]
        if len(cells) < 13 or not is_dt(cells[0]) or not is_dt(cells[8]):
            continue
        if not re.search(r"\d", cells[1]) or cells[3].strip().lower() not in ("buy", "sell"):
            continue
        try:
            t = _make_trade(
                cells[1], cells[2], cells[3], to_float(cells[4]), cells[0], to_float(cells[5]),
                to_float(cells[6]), to_float(cells[7]), cells[8], to_float(cells[9]),
                to_float(cells[-3]), to_float(cells[-2]), to_float(cells[-1]), tz,
            )
            trades[t.ticket_id] = t
        except (ValueError, TypeError):
            skipped += 1
    return list(trades.values()), skipped


# --------------------------------------------------------------------- CSV
def _header_map(header: List[str]) -> Dict[str, int]:
    idx: Dict[str, int] = {}
    time_n = price_n = 0
    for i, h in enumerate(header):
        k = re.sub(r"[^a-z]", "", h.lower())
        if k in ("position", "positionid", "ticket", "order", "deal"):
            idx.setdefault("pos", i)
        elif k == "symbol":
            idx["symbol"] = i
        elif k == "type":
            idx["type"] = i
        elif k in ("volume", "size", "lots"):
            idx["volume"] = i
        elif k == "opentime":
            idx["open_time"] = i
        elif k == "closetime":
            idx["close_time"] = i
        elif k == "time":
            idx["open_time" if time_n == 0 else "close_time"] = i
            time_n += 1
        elif k == "openprice":
            idx["open_price"] = i
        elif k == "closeprice":
            idx["close_price"] = i
        elif k == "price":
            idx["open_price" if price_n == 0 else "close_price"] = i
            price_n += 1
        elif k in ("sl", "stoploss"):
            idx["sl"] = i
        elif k in ("tp", "takeprofit"):
            idx["tp"] = i
        elif k == "commission":
            idx["commission"] = i
        elif k == "swap":
            idx["swap"] = i
        elif k == "profit":
            idx["profit"] = i
    return idx


def parse_csv(text: str, tz: ZoneInfo) -> Tuple[List[TradeIn], int]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return [], 0
    sample = "\n".join(lines[:20])
    delim = max([",", ";", "\t"], key=lambda d: sample.count(d))
    rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delim))
    need = {"pos", "symbol", "type", "volume", "open_time", "close_time", "open_price", "close_price",
            "commission", "swap", "profit"}
    header_i, idx = None, {}
    for i, row in enumerate(rows):
        cand = _header_map(row)
        if need.issubset(cand):
            header_i, idx = i, cand
            break
    if header_i is None:
        return [], 0

    def get(row: List[str], key: str) -> str:
        j = idx.get(key)
        return row[j].strip() if j is not None and j < len(row) else ""

    trades: Dict[int, TradeIn] = {}
    skipped = 0
    for row in rows[header_i + 1:]:
        if not any(c.strip() for c in row):
            continue
        if not is_dt(get(row, "open_time")) or not is_dt(get(row, "close_time")):
            skipped += 1
            continue
        try:
            t = _make_trade(
                get(row, "pos"), get(row, "symbol"), get(row, "type"), to_float(get(row, "volume")),
                get(row, "open_time"), to_float(get(row, "open_price")), to_float(get(row, "sl")),
                to_float(get(row, "tp")), get(row, "close_time"), to_float(get(row, "close_price")),
                to_float(get(row, "commission")), to_float(get(row, "swap")), to_float(get(row, "profit")), tz,
            )
            trades[t.ticket_id] = t
        except (ValueError, TypeError):
            skipped += 1
    return list(trades.values()), skipped


def parse_report(filename: str, data: bytes, tz_name: str = "UTC") -> Tuple[List[TradeIn], int]:
    """Return (trades, skipped_rows). Raises ValueError if nothing usable is found."""
    tz = ZoneInfo(tz_name)
    text = decode_bytes(data)
    name = (filename or "").lower()
    head = text[:50000].lower()
    is_html = name.endswith((".htm", ".html")) or (not name.endswith((".csv", ".txt")) and "<table" in head)
    trades, skipped = parse_html(text, tz) if is_html else parse_csv(text, tz)
    if not trades:
        raise ValueError(
            "No closed positions found. Export the MT5 History report as HTML (or CSV with a header row "
            "that includes Position, Symbol, Type, Volume, Time, Price, S/L, T/P, Commission, Swap, Profit)."
        )
    return trades, skipped
