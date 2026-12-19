from typing import Dict, List

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from src.models import Trade
from src.schemas import TradeIn
from src.services.discipline_engine import evaluate_trade

CHUNK = 500


def upsert_trades(db: Session, items: List[TradeIn]) -> int:
    """Idempotent bulk upsert keyed on ticket_id. Returns the number of distinct rows written."""
    rows: Dict[int, dict] = {}
    for it in items:
        net = it.net_profit_usc
        if net is None:
            net = it.profit_usc + it.swap_usc + it.commission_usc
        close_time = it.close_time if it.status == "CLOSED" else None
        close_price = it.close_price if it.status == "CLOSED" else None
        has_sl, rrr, reasons = evaluate_trade(it.order_type, it.open_price, close_price, it.sl_price, net, it.status)
        rows[it.ticket_id] = dict(
            ticket_id=it.ticket_id,
            position_id=it.position_id if it.position_id is not None else it.ticket_id,
            symbol=it.symbol,
            order_type=it.order_type,
            volume=it.volume,
            open_time=it.open_time,
            close_time=close_time,
            open_price=it.open_price,
            sl_price=it.sl_price,
            tp_price=it.tp_price,
            close_price=close_price,
            profit_usc=it.profit_usc,
            swap_usc=it.swap_usc,
            commission_usc=it.commission_usc,
            net_profit_usc=net,
            status=it.status,
            realized_rrr=rrr,
            has_sl=has_sl,
            is_compliant=not reasons,
            violation_reasons=reasons,
        )
    if not rows:
        return 0
    values = list(rows.values())
    for i in range(0, len(values), CHUNK):
        stmt = pg_insert(Trade).values(values[i:i + CHUNK])
        update_cols = {
            c.name: stmt.excluded[c.name]
            for c in Trade.__table__.columns
            if c.name not in ("ticket_id", "created_at", "updated_at")
        }
        update_cols["updated_at"] = func.now()
        db.execute(stmt.on_conflict_do_update(index_elements=[Trade.ticket_id], set_=update_cols))
    db.commit()
    return len(values)
