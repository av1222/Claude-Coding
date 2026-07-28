# Deployment

Per the approved plan: **Render** (Django API + managed Postgres + nightly Sheets-sync cron) and **Vercel** (Next.js frontend). Both have generous free/low-cost tiers suited to a small business. Neither can be provisioned by Claude — creating accounts and entering payment details requires you.

## 1. Backend — Render

1. Push this repo to GitHub (or GitLab).
2. In Render, "New" → "Blueprint", point it at the repo — it will read [`render.yaml`](../render.yaml) at the root and create the web service, Postgres database, and the Sheets-sync cron job together.
3. Once created, set these env vars on the `crm-backend` service (Render dashboard → Environment):
   - `ALLOWED_HOSTS` → the Render-assigned hostname (e.g. `crm-backend.onrender.com`)
   - `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` → your Vercel frontend URL, once you have it (step 2)
   - `GOOGLE_SHEETS_CREDENTIALS_JSON` / `GOOGLE_SHEETS_SPREADSHEET_ID` → once you've set up the service account (see `backend/services/sheets_sync.py` docstring)
   - `SENTRY_DSN` → optional, if you set up a free Sentry project
4. `SECRET_KEY` and `DATABASE_URL` are wired automatically by the blueprint.
5. After first deploy, create your own login: Render dashboard → Shell → `python manage.py createsuperuser`.

## 2. Frontend — Vercel

1. Import the repo into Vercel, set the project root to `frontend/`.
2. Set env var `API_ORIGIN` to your Render backend's URL (e.g. `https://crm-backend.onrender.com`) — this is what `next.config.ts`'s rewrite proxies `/api/*` to.
3. Deploy. Vercel gives you a preview URL per push and a production URL on merge to `main` — matches the review-before-live workflow already in place locally.
4. Once you have the Vercel URL, go back to Render and set `CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` to it, then redeploy the backend.

## 3. Backups

Render's managed Postgres takes automated backups, but an independent off-platform copy is worth having for real financial data. A simple approach once live:

```bash
pg_dump "$DATABASE_URL" | gzip > backup-$(date +%F).sql.gz
# upload backup-*.sql.gz to Cloudflare R2 (or any S3-compatible bucket) on a schedule
```

Cloudflare R2 has no egress fees, which matters if you're pulling backups down for local safekeeping. Wire this as a second Render cron job once a bucket exists.

## 4. Monitoring

Set `SENTRY_DSN` (free tier) on the backend once you have a project — `config/settings.py` already initializes it conditionally, so nothing else changes. Without it, errors are only visible in Render's log tail.

## What Claude can't do here

Creating the Render/Vercel/Cloudflare/Sentry accounts, entering payment details, and authorizing the GitHub connection all require you directly — these fall under actions Claude won't perform even with permission (account creation, payment entry). Once accounts exist, ask Claude to help with anything env-var/config-level from here.
