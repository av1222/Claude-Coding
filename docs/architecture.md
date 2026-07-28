# Architecture

Replacing Hawks Fintech with a custom, self-hosted CRM/ERP. Full rationale and phase plan in the original approved plan; this doc tracks the as-built decisions.

## Stack

| Layer | Choice |
|---|---|
| Backend | Django + Django REST Framework (Python) |
| Database | PostgreSQL in production; SQLite for local dev (no Docker/Postgres install required) |
| Frontend | Next.js (React + TypeScript) + Tailwind, installable PWA |
| Auth | DRF session auth, proxied same-origin from the Next.js frontend; SimpleJWT also enabled for a future native client |
| RBAC | Django Groups/Permissions: `Owner`, `Accountant`, `Sales`, `Warehouse` (see `apps/accounts_auth/management/commands/bootstrap_groups.py`) |
| Hosting (planned) | Render (API + Postgres + cron) + Vercel (frontend) |

## Domain model — double-entry ledger core

Every financial event is a balanced `JournalEntry` (immutable once posted — corrections are reversing entries, never edits). Sales/purchases/payments are posting triggers, not a second source of truth.

- `Account` (`apps/coa`) — chart of accounts, hierarchical, `is_group` accounts never receive postings directly.
- `Party` (`apps/parties`) — customer/vendor master; auto-creates its own AR and AP subsidiary ledger `Account`s on creation.
- `BankAccount` (`apps/banking`) — auto-creates its own ledger `Account` under Bank.
- `JournalEntry` / `JournalLine` (`apps/coa`) — the ledger itself; `sum(debit) == sum(credit)` enforced in `services/posting.py` before anything commits.
- `services/posting.py` — the only place documents are allowed to turn into ledger entries. All functions are wrapped in `transaction.atomic()` with row locking on the affected accounts.
- `apps/reports` — read-only report queries over `JournalLine` (ledger statement today; P&L/Balance Sheet/aging land in later phases).

## Bootstrap order (fresh environment)

1. `python manage.py migrate`
2. `python manage.py bootstrap_coa` — creates the default account tree (Assets/Bank/Cash/AR/Inventory/GST Input, Liabilities/AP/GST Output, Equity, Income, Expenses) that `apps/parties` and `apps/banking` signals rely on to exist.
3. `python manage.py bootstrap_groups` — creates RBAC groups. Safe to re-run after adding models to later apps (inventory/sales/purchases/payments) — it skips permissions for models that don't exist yet.

## Status

- **Done:** Phase 0 (auth/RBAC/admin) + Phase 1 (chart of accounts, parties, bank accounts, manual journal entries, ledger statement report) — verified end-to-end through the browser.
- **Next:** Phase 2 (inventory) → Phase 3/4 (purchases/sales auto-posting) → Phase 5 (payments) → Phase 6 (P&L/Balance Sheet) → Phase 7 (Google Sheets sync) → Phase 8 (Hawks Fintech data migration, gated on getting a real export sample).
