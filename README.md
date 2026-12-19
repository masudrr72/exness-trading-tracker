# Exness MT5 Trading History & Discipline Tracker

A mirror of your Exness MT5 **Standard Cent** account for phone and PC: trades opened/closed, net P&L (USC + BDT),
the gap to your monthly living-cost target, and a 0–100 **Discipline Score** with a "STOP TRADING TODAY" circuit breaker.

```
MT5 terminal (Windows PC)            Supabase Postgres
   └─ sync_agent/sync.py ──HTTPS──▶  backend/ (FastAPI on Render) ──▶ database/schema.sql
                                          ▲
        Phone / PC browser ── frontend/ (Next.js PWA on Vercel)
        (also: upload an MT5 HTML/CSV report from the phone)
```

All three services run on free tiers ($0/month).

## Folder layout
```
exness-discipline-tracker/
├── README.md
├── requirements.txt        # Python deps for backend + sync agent (single file)
├── .gitignore              # single ignore file for the whole repo
├── render.yaml             # Render blueprint for the backend
├── database/
│   └── schema.sql          # run once in Supabase SQL Editor
├── backend/                # FastAPI API
│   ├── Dockerfile
│   ├── .env.example
│   └── src/
├── sync_agent/             # Windows MT5 connector
│   ├── sync.py
│   ├── run_sync.bat
│   └── .env.example
└── frontend/               # Next.js PWA (npm)
```
Keep your Python virtual environment **outside** this folder (or it is ignored by `.gitignore`).

## 1. Database (Supabase)
1. Create a free project at supabase.com.
2. SQL Editor → paste `database/schema.sql` → Run. (Safe to re-run; seeds your default settings row.)
3. Project Settings → Database → Connection string → **Session pooler** (IPv4, works on Render free). This is your `DATABASE_URL`.

## 2. Backend (Render)
1. Push this repo to GitHub. On Render: New → Blueprint (uses `render.yaml`). If you create a Web Service by hand instead: runtime Docker, leave Root Directory empty, Dockerfile path `backend/Dockerfile`.
2. Environment variables: `DATABASE_URL` (from step 1), `API_KEY` (any long random string; generate with
   `python -c "import secrets;print(secrets.token_urlsafe(32))"`), optional `CORS_ORIGINS` (your Vercel URL), `REPORT_TIMEZONE` (default `UTC`).
3. Check `https://<your-service>.onrender.com/health` → `{"status":"ok"}`. API docs: `/docs`.
4. Free tier sleeps after inactivity; the first request can take ~30 s. The sync agent and the web app both retry/tell you.

Local run (from the repo root): `pip install -r requirements.txt`, then `cd backend`, copy `.env.example` to `.env`, and run `uvicorn src.main:app --reload`

## 3. Sync agent (Windows PC with MT5 installed)
1. Exness Personal Area → your MT5 account → set/reset the **investor (read-only) password**. Never use the trading password.
2. `pip install -r requirements.txt` from the repo root (the one file covers backend and agent; `run_sync.bat` also does this for you). Then `cd sync_agent`, copy `.env.example` to `.env`, fill in `MT5_LOGIN`, `MT5_PASSWORD` (investor), `MT5_SERVER`, `BACKEND_SYNC_URL`, `BACKEND_API_KEY`.
3. Log in to the account once in the MT5 terminal, then double-click `run_sync.bat` (creates a venv, installs requirements, syncs).
4. Automatic syncing:
   - `run_sync.bat --no-pause --loop` keeps running and syncs every `SYNC_INTERVAL_MINUTES`, or
   - Windows Task Scheduler → run `run_sync.bat` with argument `--no-pause` every 5–15 minutes.
5. Runs are idempotent (upsert on ticket id), so re-running never duplicates trades. Default lookback is 90 days (`SYNC_LOOKBACK_DAYS`).

The official `MetaTrader5` Python package works only on Windows with the desktop terminal running.

## 4. Frontend (Vercel)
1. Import the repo on vercel.com, set **Root Directory** to `frontend`.
2. Environment variable `NEXT_PUBLIC_API_URL` = your Render URL (no trailing slash). Deploy.
3. Open the site, enter your `API_KEY` once (stored only in that browser's localStorage).
4. Install as an app: Android Chrome → menu → *Install app*; iPhone Safari → Share → *Add to Home Screen*.

Local run: `cd frontend && npm install && cp .env.example .env.local && npm run dev`

## Phone-only workflow (PC off)
In MT5 mobile/desktop: History → set date range → Report → HTML (or CSV). In the web app tap **Upload MT5 report**.
The parser reads the *Positions* table (HTML) or a CSV with a header row; re-uploading is safe.

## How the numbers work
- **Timezone:** every day/week/month boundary is `Asia/Dhaka` (UTC+6). Weeks run Monday–Sunday.
- **Currency:** MT5 values are USC (cents). `BDT = USC / 100 × USD_TO_BDT_RATE`.
- **Targets:** monthly = `monthly_target_bdt / rate × 100` USC (6,500 BDT @ 124.80 = 5,208.33 USC). Daily = monthly / 22, weekly = monthly / 4.33 (both editable in Settings).
- **Balance:** `starting_balance_usc` + the sum of all closed trades' net P&L. Deposits/withdrawals are not tracked: edit the starting balance in Settings if you top up.
- **One row per position** (`ticket_id` = MT5 position id). Deals are aggregated: `net = profit + swap + commission`; partial closes are merged (volume-weighted close price, last close time).
- **Stop loss:** taken from the opening deal (initial SL). If none was set at entry, the SL on the position/closing deal is used.
- **Realized RRR** = price moved ÷ distance to the stop (R multiples). Winners closed below **1.5R** are flagged as fear-based early exits.

### Discipline score
For each day with trades, five rules are scored 0–1 and averaged; the period score is the mean over days (no trades = 100%).

| Rule | Check |
|---|---|
| Daily loss | net loss ≤ 10% of active deposit (120 USC) |
| Losing trades | ≤ 2 losing trades per day |
| Stop loss | fraction of trades with `sl_price > 0` |
| RRR discipline | fraction of winners that reached ≥ 1.5R |
| Pair focus | ≤ 3 distinct symbols per day |

**Circuit breaker** (always "today" in Dhaka, whatever date you view): locked when today's losing trades ≥ 2 or today's net loss ≥ 10% of the active deposit.

## API summary (all except `/health` need header `X-API-Key`)
`GET /health` · `POST /api/v1/sync` · `POST /api/v1/upload-report` (multipart `file`) · `GET /api/v1/dashboard?period=daily|weekly|monthly&date=YYYY-MM-DD` · `GET|PUT /api/v1/settings`

`gross_loss_usc` and `avg_loss_usc` are negative numbers; `profit_factor` is `null` when there are no losing trades.

## Notes
- The dashboard endpoint is also API-key protected (your balance and trades are private). The web app asks for the key once.
- Exness server time is UTC. If your terminal shows a different offset, set `MT5_SERVER_UTC_OFFSET_HOURS` (sync agent) / `REPORT_TIMEZONE` (backend).
- Keep `.env` files out of git (already in `.gitignore`).
