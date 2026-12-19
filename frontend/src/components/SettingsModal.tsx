"use client";

import { useEffect, useState } from "react";
import Modal from "./Modal";
import { getSettings, putSettings } from "@/lib/api";
import type { Settings } from "@/lib/types";

const FIELDS: { key: keyof Settings; label: string; hint?: string; int?: boolean }[] = [
  { key: "starting_balance_usc", label: "Active account deposit (USC)", hint: "Base for the 5% risk and 10% daily-loss limits" },
  { key: "total_reserve_usc", label: "Total trading reserve (USC)" },
  { key: "active_deposit_pct", label: "Active deposit share (%)" },
  { key: "monthly_target_bdt", label: "Monthly target (BDT)" },
  { key: "usd_to_bdt_rate", label: "USD → BDT rate" },
  { key: "risk_per_trade_pct", label: "Risk per trade (% of active deposit)" },
  { key: "max_daily_loss_pct", label: "Max daily loss (% of active deposit)" },
  { key: "max_daily_losses", label: "Max losing trades per day", int: true },
  { key: "target_rrr", label: "Target risk-to-reward (1 : N)" },
  { key: "max_daily_pairs", label: "Max pairs per day", int: true },
  { key: "trading_days_per_month", label: "Trading days per month", int: true },
  { key: "weeks_per_month", label: "Weeks per month" },
];

export default function SettingsModal({
  apiKey,
  onClose,
  onSaved,
  onLogout,
}: {
  apiKey: string;
  onClose: () => void;
  onSaved: () => void;
  onLogout: () => void;
}) {
  const [form, setForm] = useState<Record<string, string> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let alive = true;
    getSettings(apiKey)
      .then((s) => {
        if (!alive) return;
        const f: Record<string, string> = {};
        FIELDS.forEach(({ key }) => (f[key] = String(s[key])));
        setForm(f);
      })
      .catch((e: Error) => alive && setError(e.message));
    return () => {
      alive = false;
    };
  }, [apiKey]);

  async function save() {
    if (!form) return;
    const body: Record<string, number> = {};
    for (const f of FIELDS) {
      const n = Number(form[f.key]);
      if (!Number.isFinite(n) || n <= 0) {
        setError(`"${f.label}" must be a number greater than 0.`);
        return;
      }
      body[f.key] = f.int ? Math.round(n) : n;
    }
    setSaving(true);
    setError(null);
    try {
      await putSettings(apiKey, body as Partial<Settings>);
      onSaved();
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save settings");
    } finally {
      setSaving(false);
    }
  }

  const reserveBuffer = form ? Number(form.total_reserve_usc) * (1 - Number(form.active_deposit_pct) / 100) : NaN;

  return (
    <Modal title="Settings" onClose={onClose}>
      {!form && !error ? <p className="text-sm text-ink-300">Loading…</p> : null}
      {form ? (
        <div className="space-y-3">
          {FIELDS.map((f) => (
            <div key={f.key}>
              <label htmlFor={f.key} className="mb-1 block text-sm text-ink-300">
                {f.label}
              </label>
              <input
                id={f.key}
                inputMode="decimal"
                className="field font-mono"
                value={form[f.key]}
                onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
              />
              {f.hint ? <p className="mt-1 text-xs text-ink-400">{f.hint}</p> : null}
            </div>
          ))}
          {Number.isFinite(reserveBuffer) ? (
            <p className="text-xs text-ink-400">Reserve buffer kept outside MT5: {reserveBuffer.toFixed(0)} USC</p>
          ) : null}
        </div>
      ) : null}
      {error ? <p role="alert" className="mt-3 text-sm text-loss">{error}</p> : null}
      <div className="mt-5 flex items-center justify-between gap-2">
        <button className="btn" onClick={onLogout}>
          Forget API key
        </button>
        <div className="flex gap-2">
          <button className="btn" onClick={onClose}>
            Cancel
          </button>
          <button className="btn btn-primary" onClick={save} disabled={!form || saving}>
            {saving ? "Saving…" : "Save settings"}
          </button>
        </div>
      </div>
    </Modal>
  );
}
