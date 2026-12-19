from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, BIGINT

from src.database import Base


def _num(precision: int = 20, scale: int = 6, **kw) -> Numeric:
    return Numeric(precision, scale, asdecimal=False)


class Trade(Base):
    __tablename__ = "trades"

    ticket_id = Column(BIGINT, primary_key=True, autoincrement=False)
    position_id = Column(BIGINT)
    symbol = Column(String(32), nullable=False)
    order_type = Column(String(4), nullable=False)
    volume = Column(_num(18, 4), nullable=False, default=0, server_default=text("0"))
    open_time = Column(DateTime(timezone=True), nullable=False)
    close_time = Column(DateTime(timezone=True))
    open_price = Column(_num(), nullable=False, default=0, server_default=text("0"))
    sl_price = Column(_num(), nullable=False, default=0, server_default=text("0"))
    tp_price = Column(_num(), nullable=False, default=0, server_default=text("0"))
    close_price = Column(_num())
    profit_usc = Column(_num(), nullable=False, default=0, server_default=text("0"))
    swap_usc = Column(_num(), nullable=False, default=0, server_default=text("0"))
    commission_usc = Column(_num(), nullable=False, default=0, server_default=text("0"))
    net_profit_usc = Column(_num(), nullable=False, default=0, server_default=text("0"))
    status = Column(String(6), nullable=False)
    realized_rrr = Column(_num(12, 4))
    has_sl = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    is_compliant = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    violation_reasons = Column(ARRAY(Text), nullable=False, default=list, server_default=text("'{}'"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("order_type IN ('BUY','SELL')", name="trades_order_type_check"),
        CheckConstraint("status IN ('OPEN','CLOSED')", name="trades_status_check"),
        Index("idx_trades_open_time", "open_time"),
        Index("idx_trades_close_time", "close_time"),
        Index("idx_trades_status", "status"),
    )


def _setting(default, kind="num"):
    col_type = Integer if kind == "int" else Numeric(20, 4, asdecimal=False)
    return Column(col_type, nullable=False, default=default, server_default=text(str(default)))


class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(SmallInteger, primary_key=True, default=1, autoincrement=False)
    starting_balance_usc = _setting(1200)
    total_reserve_usc = _setting(4800)
    active_deposit_pct = _setting(25)
    monthly_target_bdt = _setting(6500)
    usd_to_bdt_rate = _setting(124.80)
    risk_per_trade_pct = _setting(5)
    max_daily_loss_pct = _setting(10.0)
    max_daily_losses = _setting(2, "int")
    target_rrr = _setting(3.0)
    max_daily_pairs = _setting(3, "int")
    trading_days_per_month = _setting(22, "int")
    weeks_per_month = _setting(4.33)

    __table_args__ = (CheckConstraint("id = 1", name="user_settings_single_row"),)
