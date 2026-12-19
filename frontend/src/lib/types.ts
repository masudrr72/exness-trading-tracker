export type Period = "daily" | "weekly" | "monthly";

export interface Violation {
  date: string;
  rule: string;
  message: string;
  severity: "high" | "medium" | "low";
  ticket_id: number | null;
}

export interface EquityPoint {
  time: string;
  equity_usc: number;
}

export interface DailyPnl {
  date: string;
  net_usc: number;
  compliant: boolean;
  trades: number;
}

export interface TradeRow {
  ticket_id: number;
  position_id: number | null;
  symbol: string;
  order_type: "BUY" | "SELL";
  volume: number;
  open_time: string;
  close_time: string | null;
  open_price: number;
  close_price: number | null;
  sl_price: number;
  tp_price: number;
  profit_usc: number;
  swap_usc: number;
  commission_usc: number;
  net_profit_usc: number;
  net_profit_bdt: number;
  status: "OPEN" | "CLOSED";
  realized_rrr: number | null;
  has_sl: boolean;
  is_compliant: boolean;
  violation_reasons: string[];
}

export interface DashboardData {
  period: Period;
  date: string;
  range_start: string;
  range_end: string;
  usd_to_bdt_rate: number;
  total_opened_trades: number;
  total_closed_trades: number;
  active_open_trades: number;
  winning_trades: number;
  losing_trades: number;
  breakeven_trades: number;
  win_rate_pct: number;
  gross_profit_usc: number;
  gross_loss_usc: number;
  net_profit_usc: number;
  net_profit_bdt: number;
  current_balance_usc: number;
  current_balance_bdt: number;
  profit_factor: number | null;
  avg_win_usc: number;
  avg_loss_usc: number;
  avg_realized_rrr: number | null;
  best_trade_usc: number;
  worst_trade_usc: number;
  period_target_usc: number;
  period_target_bdt: number;
  achieved_pct: number;
  remaining_gap_usc: number;
  remaining_gap_bdt: number;
  surplus_usc: number;
  surplus_bdt: number;
  discipline_score: number;
  rule_scores: Record<string, number>;
  today_date: string;
  today_losses_count: number;
  today_net_pnl_usc: number;
  is_trading_locked: boolean;
  lock_message: string | null;
  max_daily_loss_usc: number;
  risk_per_trade_usc: number;
  max_daily_losses: number;
  max_daily_pairs: number;
  target_rrr: number;
  violations: Violation[];
  equity_curve: EquityPoint[];
  daily_pnl_series: DailyPnl[];
  trades: TradeRow[];
}

export interface Settings {
  starting_balance_usc: number;
  total_reserve_usc: number;
  active_deposit_pct: number;
  monthly_target_bdt: number;
  usd_to_bdt_rate: number;
  risk_per_trade_pct: number;
  max_daily_loss_pct: number;
  max_daily_losses: number;
  target_rrr: number;
  max_daily_pairs: number;
  trading_days_per_month: number;
  weeks_per_month: number;
}

export interface UploadResult {
  parsed: number;
  upserted: number;
  skipped_rows: number;
  filename: string;
}
