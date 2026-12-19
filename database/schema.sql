-- Exness MT5 Trading History & Discipline Tracker
-- Run this once in the Supabase SQL Editor (safe to re-run).

CREATE TABLE IF NOT EXISTS trades (
    ticket_id         BIGINT PRIMARY KEY,               -- MT5 position id (one row per position)
    position_id       BIGINT,
    symbol            VARCHAR(32)  NOT NULL,
    order_type        VARCHAR(4)   NOT NULL CHECK (order_type IN ('BUY', 'SELL')),
    volume            NUMERIC(18,4) NOT NULL DEFAULT 0,
    open_time         TIMESTAMPTZ  NOT NULL,
    close_time        TIMESTAMPTZ,
    open_price        NUMERIC(20,6) NOT NULL DEFAULT 0,
    sl_price          NUMERIC(20,6) NOT NULL DEFAULT 0,
    tp_price          NUMERIC(20,6) NOT NULL DEFAULT 0,
    close_price       NUMERIC(20,6),
    profit_usc        NUMERIC(20,6) NOT NULL DEFAULT 0,
    swap_usc          NUMERIC(20,6) NOT NULL DEFAULT 0,
    commission_usc    NUMERIC(20,6) NOT NULL DEFAULT 0,
    net_profit_usc    NUMERIC(20,6) NOT NULL DEFAULT 0,
    status            VARCHAR(6)   NOT NULL CHECK (status IN ('OPEN', 'CLOSED')),
    realized_rrr      NUMERIC(12,4),
    has_sl            BOOLEAN      NOT NULL DEFAULT FALSE,
    is_compliant      BOOLEAN      NOT NULL DEFAULT TRUE,
    violation_reasons TEXT[]       NOT NULL DEFAULT '{}',
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_trades_open_time  ON trades (open_time);
CREATE INDEX IF NOT EXISTS idx_trades_close_time ON trades (close_time);
CREATE INDEX IF NOT EXISTS idx_trades_status     ON trades (status);

CREATE TABLE IF NOT EXISTS user_settings (
    id                     SMALLINT PRIMARY KEY DEFAULT 1 CHECK (id = 1),   -- single-row config
    starting_balance_usc   NUMERIC(20,4) NOT NULL DEFAULT 1200,   -- active account deposit (X)
    total_reserve_usc      NUMERIC(20,4) NOT NULL DEFAULT 4800,   -- total trading reserve (Z)
    active_deposit_pct     NUMERIC(20,4) NOT NULL DEFAULT 25,
    monthly_target_bdt     NUMERIC(20,4) NOT NULL DEFAULT 6500,
    usd_to_bdt_rate        NUMERIC(20,4) NOT NULL DEFAULT 124.80,
    risk_per_trade_pct     NUMERIC(20,4) NOT NULL DEFAULT 5,
    max_daily_loss_pct     NUMERIC(20,4) NOT NULL DEFAULT 10.0,
    max_daily_losses       INTEGER       NOT NULL DEFAULT 2,
    target_rrr             NUMERIC(20,4) NOT NULL DEFAULT 3.0,
    max_daily_pairs        INTEGER       NOT NULL DEFAULT 3,
    trading_days_per_month INTEGER       NOT NULL DEFAULT 22,
    weeks_per_month        NUMERIC(20,4) NOT NULL DEFAULT 4.33
);

INSERT INTO user_settings (id) VALUES (1) ON CONFLICT (id) DO NOTHING;

-- The FastAPI backend connects with the database owner role, which bypasses RLS.
-- Enabling RLS (with no policies) blocks anyone using the public Supabase anon key.
ALTER TABLE trades        ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_settings ENABLE ROW LEVEL SECURITY;
