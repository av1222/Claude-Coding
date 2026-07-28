# Deployment

Two paths: a **free** stack (this section) or paying Render for its own Postgres/cron (see "Paid alternative" below). The free stack has one real tradeoff: the backend spins down after 15 minutes idle, so the first request after a quiet spell takes ~30-50 seconds to wake up. Fine for occasional/end-of-day use; annoying if you're in the app constantly.

Neither Render, Vercel, nor Neon accounts can be created by Claude — that requires you directly (account creation, payment details).

## 1. Database — Neon (free, no expiry)

1. Sign up at neon.tech (free tier: 1 project, generous storage, **does not expire** — unlike Render's own free Postgres, which is deleted after 30-90 days).
2. Create a project, then copy its connection string (Neon dashboard → Connection Details) — looks like `postgres://user:password@ep-xxx.neon.tech/dbname?sslmode=require`.
3. Keep this for step 2 below.

## 2. Backend — Render (free web service)

1. Sign up at render.com.
2. Dashboard → **New** → **Blueprint** → connect GitHub → select this repo. It reads [`render.yaml`](../render.yaml), which now requests the **free** web service plan (no database, no cron — see the comment in that file for why).
3. On the `crm-backend` service → **Environment**, set:
   - `DATABASE_URL` → the Neon connection string from step 1
   - `ALLOWED_HOSTS` → the hostname Render gives you (e.g. `crm-backend.onrender.com`)
   - `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` → your Vercel URL (step 3 below)
   - `GOOGLE_SHEETS_CREDENTIALS_JSON` / `GOOGLE_SHEETS_SPREADSHEET_ID` → once you've set up the service account (see `backend/services/sheets_sync.py` docstring)
4. Shell tab → `python manage.py createsuperuser` for your real login.

## 3. Frontend — Vercel (free)

1. Import the repo, root directory `frontend`.
2. Env var `API_ORIGIN` = your Render URL (e.g. `https://crm-backend.onrender.com`).
3. Deploy, then go back to Render and set `CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` to the Vercel URL it gives you, and redeploy.

## 4. Google Sheets sync — manual instead of a paid cron

Render cron jobs carry a minimum ~$1/mo charge even when idle. Skip it: the Inventory page already has a **"Sync now (export)"** button in the Owner-only panel — click it whenever you want to push stock to the Sheet. If you later want it automatic without paying for Render's cron, a free GitHub Actions scheduled workflow calling `python manage.py sync_stock_to_sheets` against the deployed backend is the usual free path.

## Paid alternative (simpler, ~$14-17/mo)

If the cold-start delay bothers you more than the cost does: use the *previous* version of `render.yaml` (`git log -- render.yaml` to find it) which lets Render's Blueprint provision its own Postgres (`basic-256mb`, ~$7/mo) and a cron job (~$1-3/mo) alongside a non-free web service plan (`starter`, ~$7/mo) — no Neon account needed, everything lives in one Render dashboard.

## Backups

Whichever database you use, an independent off-platform copy is worth having for real financial data:

```bash
pg_dump "$DATABASE_URL" | gzip > backup-$(date +%F).sql.gz
```

Neon has its own point-in-time restore on paid plans; for the free tier, run the above manually every so often and keep the file somewhere safe (or upload to Cloudflare R2, which has no egress fees).

## Monitoring

Set `SENTRY_DSN` (Sentry's free tier) on the backend once you have a project — `config/settings.py` already initializes it conditionally. Without it, errors are only visible in Render's log tail.

## What Claude can't do here

Creating the Render/Vercel/Neon/Sentry accounts, entering payment details, and authorizing the GitHub connection all require you directly. Once accounts exist, ask Claude to help with anything env-var/config-level from here.
