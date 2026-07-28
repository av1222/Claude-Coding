# Architecture

Replacing Hawks Fintech with a custom, self-hosted CRM/ERP. Full rationale and phase plan in the original approved plan; this doc tracks the as-built decisions.

## Stack

| Layer | Choice |
|---|---|
| Backend | Django + Django REST Framework (Python) |
| Database | PostgreSQL in production; SQLite for local dev (no Docker/Postgres install required) |
| Frontend | Next.js (React + TypeScript) + Tailwind, installable PWA with a basic offline app-shell service worker |
| Auth | DRF session auth, proxied same-origin from the Next.js frontend; SimpleJWT also enabled for a future native client |
| RBAC | Django Groups/Permissions: `Owner`, `Accountant`, `Sales`, `Warehouse` (see `apps/accounts_auth/management/commands/bootstrap_groups.py`) |
| Hosting | Render (API + Postgres + nightly Sheets-sync cron) + Vercel (frontend) — see [`docs/deployment.md`](deployment.md) |

## Domain model — double-entry ledger core

Every financial event is a balanced `JournalEntry` (immutable once posted — corrections are reversing entries, never edits). Sales/purchases/payments are posting triggers, not a second source of truth.

- `Account` (`apps/coa`) — chart of accounts, hierarchical, `is_group` accounts never receive postings directly.
- `Party` (`apps/parties`) — customer/vendor master; auto-creates its own AR and AP subsidiary ledger `Account`s on creation.
- `BankAccount` (`apps/banking`) — auto-creates its own ledger `Account` under Bank.
- `JournalEntry` / `JournalLine` (`apps/coa`) — the ledger itself; `sum(debit) == sum(credit)` enforced in `services/posting.py` before anything commits.
- `InventoryItem` / `StockMovement` (`apps/inventory`) — running weighted-average cost; `services/inventory.py` is the only place `qty_on_hand`/`avg_cost` change.
- `PurchaseBill` (`apps/purchases`) / `SalesInvoice` (`apps/sales`) — auto-post to the ledger and inventory via `services/purchases.py` / `services/sales.py`; sales invoices additionally recognize COGS at the item's avg_cost at time of sale.
- `Payment` / `PaymentAllocation` (`apps/payments`) — unified receipts/payments, allocated against invoices/bills via `services/payments.py`; unallocated amounts sit as on-account advances.
- `apps/reports` — all report math lives in `apps/reports/services.py`: ledger statement, stock valuation, aging/outstanding (receivable & payable), Profit & Loss, and Balance Sheet (with a `balanced` field — Assets == Liabilities + Equity + Retained Earnings is checked on every call, not just assumed).
- `apps/sheets_sync` — Google Sheets stock sync: one-directional export (safe, no conflict risk) plus an explicit, audited bulk-import path (preview/diff before commit, every run logged to `ImportBatch`). Gated on a real Google service account — see `services/sheets_sync.py`'s docstring.
- `apps/migration_hawks` — scaffolded but **not implemented**; gated on a real Hawks Fintech export sample from the user (see that app's management command docstring for exactly what's needed).

## Bootstrap order (fresh environment)

1. `python manage.py migrate`
2. `python manage.py bootstrap_coa` — creates the default account tree (Assets/Bank/Cash/AR/Inventory/GST Input, Liabilities/AP/GST Output, Equity, Income, Expenses) that `apps/parties` and `apps/banking` signals rely on to exist.
3. `python manage.py bootstrap_groups` — creates RBAC groups. Safe to re-run after adding models to later apps — it skips permissions for models that don't exist yet.

## Status

All ten phases from the approved plan are built:

- **Phase 0-1:** Auth/RBAC/admin + ledger core (chart of accounts, parties, bank accounts, manual journal entries, ledger statement).
- **Phase 2:** Inventory (items, stock movements, weighted-average costing, valuation report).
- **Phase 3-4:** Purchase bills and sales invoices, both auto-posting to the ledger and inventory (sales additionally posts COGS).
- **Phase 5:** Payments in/out with allocation against invoices/bills and an aging/outstanding report.
- **Phase 6:** Profit & Loss and Balance Sheet reports — verified to balance exactly against real posted data.
- **Phase 7:** Google Sheets stock sync (export + audited bulk import) — code-complete, needs a real Google service account credential to run live (see `docs/deployment.md`).
- **Phase 8:** Hawks Fintech migration — scaffolded only; blocked on a real export sample, its format, and a reconciled trial balance from the user.
- **Phase 9:** Production hardening (HSTS/secure cookies when `DEBUG=False`), optional Sentry wiring, Render/Vercel deploy configs (`render.yaml`, `backend/Procfile`, `backend/build.sh`), and a basic offline PWA shell — actual hosting still needs the user to create the Render/Vercel/Cloudflare accounts themselves.

Every phase was verified against real posted data (shell + API + browser), not just unit-level assumptions — the Balance Sheet's `balanced` check passing across purchases, sales, and payments together is the strongest end-to-end correctness signal.
