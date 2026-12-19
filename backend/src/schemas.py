from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _aware(v: Optional[datetime]) -> Optional[datetime]:
    if v is not None and v.tzinfo is None:
        return v.replace(tzinfo=timezone.utc)
    return v


# ---------------------------------------------------------------- ingestion
class TradeIn(BaseModel):
    ticket_id: int
    position_id: Optional[int] = None
    symbol: str = Field(min_length=1, max_length=32)
    order_type: Literal["BUY", "SELL"]
    volume: float = 0.0
    open_time: datetime
    close_time: Optional[datetime] = None
    open_price: float = 0.0
    sl_price: float = 0.0
    tp_price: float = 0.0
    close_price: Optional[float] = None
    profit_usc: float = 0.0
    swap_usc: float = 0.0
    commission_usc: float = 0.0
    net_profit_usc: Optional[float] = None
    status: Literal["OPEN", "CLOSED"]

    @field_validator("order_type", "status", mode="before")
    @classmethod
    def _upper(cls, v):
        return v.strip().upper() if isinstance(v, str) else v

    @field_validator("symbol", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("open_time", "close_time", mode="after")
    @classmethod
    def _tz(cls, v):
        return _aware(v)


class SyncPayload(BaseModel):
    trades: List[TradeIn] = Field(default_factory=list, max_length=5000)


class SyncResult(BaseModel):
    received: int
    upserted: int


class UploadResult(BaseModel):
    parsed: int
    upserted: int
    skipped_rows: int
    filename: str


# ----------------------------------------------------------------- settings
class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    starting_balance_usc: float
    total_reserve_usc: float
    active_deposit_pct: float
    monthly_target_bdt: float
    usd_to_bdt_rate: float
    risk_per_trade_pct: float
    max_daily_loss_pct: float
    max_daily_losses: int
    target_rrr: float
    max_daily_pairs: int
    trading_days_per_month: int
    weeks_per_month: float


class SettingsUpdate(BaseModel):
    starting_balance_usc: Optional[float] = Field(default=None, gt=0)
    total_reserve_usc: Optional[float] = Field(default=None, gt=0)
    active_deposit_pct: Optional[float] = Field(default=None, gt=0, le=100)
    monthly_target_bdt: Optional[float] = Field(default=None, gt=0)
    usd_to_bdt_rate: Optional[float] = Field(default=None, gt=0)
    risk_per_trade_pct: Optional[float] = Field(default=None, gt=0, le=100)
    max_daily_loss_pct: Optional[float] = Field(default=None, gt=0, le=100)
    max_daily_losses: Optional[int] = Field(default=None, ge=1)
    target_rrr: Optional[float] = Field(default=None, gt=0)
    max_daily_pairs: Optional[int] = Field(default=None, ge=1)
    trading_days_per_month: Optional[int] = Field(default=None, ge=1, le=31)
    weeks_per_month: Optional[float] = Field(default=None, gt=0)


# ---------------------------------------------------------------- dashboard
class ViolationOut(BaseModel):
    date: str
    rule: str
    message: str
    severity: Literal["high", "medium", "low"]
    ticket_id: Optional[int] = None


class EquityPoint(BaseModel):
    time: datetime
    equity_usc: float


class DailyPnl(BaseModel):
    date: str
    net_usc: float
    compliant: bool
    trades: int


class TradeOut(BaseModel):
    ticket_id: int
    position_id: Optional[int]
    symbol: str
    order_type: str
    volume: float
    open_time: datetime
    close_time: Optional[datetime]
    open_price: float
    close_price: Optional[float]
    sl_price: float
    tp_price: float
    profit_usc: float
    swap_usc: float
    commission_usc: float
    net_profit_usc: float
    net_profit_bdt: float
    status: str
    realized_rrr: Optional[float]
    has_sl: bool
    is_compliant: bool
    violation_reasons: List[str]


class DashboardResponse(BaseModel):
    period: str
    date: str
    range_start: str
    range_end: str
    usd_to_bdt_rate: float

    total_opened_trades: int
    total_closed_trades: int
    active_open_trades: int
    winning_trades: int
    losing_trades: int
    breakeven_trades: int
    win_rate_pct: float

    gross_profit_usc: float
    gross_loss_usc: float
    net_profit_usc: float
    net_profit_bdt: float
    current_balance_usc: float
    current_balance_bdt: float
    profit_factor: Optional[float]
    avg_win_usc: float
    avg_loss_usc: float
    avg_realized_rrr: Optional[float]
    best_trade_usc: float
    worst_trade_usc: float

    period_target_usc: float
    period_target_bdt: float
    achieved_pct: float
    remaining_gap_usc: float
    remaining_gap_bdt: float
    surplus_usc: float
    surplus_bdt: float

    discipline_score: float
    rule_scores: Dict[str, float]
    today_date: str
    today_losses_count: int
    today_net_pnl_usc: float
    is_trading_locked: bool
    lock_message: Optional[str]
    max_daily_loss_usc: float
    risk_per_trade_usc: float
    max_daily_losses: int
    max_daily_pairs: int
    target_rrr: float
    violations: List[ViolationOut]

    equity_curve: List[EquityPoint]
    daily_pnl_series: List[DailyPnl]
    trades: List[TradeOut]
