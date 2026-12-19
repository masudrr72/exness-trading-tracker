import secrets
from datetime import date as date_cls, datetime, time, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Header, HTTPException, Query, UploadFile
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from src.config import settings as app_settings
from src.database import get_db
from src.models import Trade, UserSettings
from src.schemas import (
    DashboardResponse,
    SettingsOut,
    SettingsUpdate,
    SyncPayload,
    SyncResult,
    UploadResult,
)
from src.services.discipline_engine import DHAKA, compute_dashboard, period_bounds
from src.services.report_parser import parse_report
from src.services.trade_store import upsert_trades

MAX_UPLOAD_BYTES = 15 * 1024 * 1024


def verify_api_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), app_settings.api_key.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


router = APIRouter(prefix="/api/v1", dependencies=[Depends(verify_api_key)])


def get_settings_row(db: Session) -> UserSettings:
    row = db.get(UserSettings, 1)
    if row is None:
        row = UserSettings(id=1)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


@router.post("/sync", response_model=SyncResult)
def sync_trades(payload: SyncPayload, db: Session = Depends(get_db)) -> SyncResult:
    written = upsert_trades(db, payload.trades)
    return SyncResult(received=len(payload.trades), upserted=written)


@router.post("/upload-report", response_model=UploadResult)
def upload_report(file: UploadFile = File(...), db: Session = Depends(get_db)) -> UploadResult:
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 15 MB)")
    try:
        trades, skipped = parse_report(file.filename or "", data, app_settings.report_timezone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    written = upsert_trades(db, trades)
    return UploadResult(parsed=len(trades), upserted=written, skipped_rows=skipped, filename=file.filename or "")


@router.get("/settings", response_model=SettingsOut)
def read_settings(db: Session = Depends(get_db)):
    return get_settings_row(db)


@router.put("/settings", response_model=SettingsOut)
def update_settings(body: SettingsUpdate, db: Session = Depends(get_db)):
    row = get_settings_row(db)
    for key, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    period: Literal["daily", "weekly", "monthly"] = "daily",
    date_: Optional[str] = Query(default=None, alias="date", description="YYYY-MM-DD (Asia/Dhaka)"),
    db: Session = Depends(get_db),
):
    cfg = get_settings_row(db)
    now = datetime.now(DHAKA)
    try:
        anchor = date_cls.fromisoformat(date_) if date_ else now.date()
    except ValueError:
        raise HTTPException(status_code=400, detail="date must be YYYY-MM-DD")

    _, _, start, end = period_bounds(period, anchor)
    trades = db.execute(
        select(Trade).where(
            or_(
                and_(Trade.open_time >= start, Trade.open_time < end),
                and_(Trade.close_time >= start, Trade.close_time < end),
                and_(Trade.status == "OPEN", Trade.open_time < end),
            )
        )
    ).scalars().all()

    closed_net_before = db.scalar(
        select(func.coalesce(func.sum(Trade.net_profit_usc), 0)).where(
            Trade.status == "CLOSED", Trade.close_time < start
        )
    )
    total_closed_net = db.scalar(
        select(func.coalesce(func.sum(Trade.net_profit_usc), 0)).where(Trade.status == "CLOSED")
    )
    active_open = db.scalar(select(func.count()).select_from(Trade).where(Trade.status == "OPEN"))

    t0 = datetime.combine(now.date(), time.min, tzinfo=DHAKA)
    today_closed = db.execute(
        select(Trade).where(Trade.status == "CLOSED", Trade.close_time >= t0, Trade.close_time < t0 + timedelta(days=1))
    ).scalars().all()

    return compute_dashboard(
        period=period,
        anchor=anchor,
        settings=cfg,
        trades=list(trades),
        closed_net_before_period=float(closed_net_before or 0),
        total_closed_net=float(total_closed_net or 0),
        active_open_count=int(active_open or 0),
        today_closed=list(today_closed),
        now=now,
    )
