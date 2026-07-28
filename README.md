# Business CRM/ERP

Custom ledger/inventory/sales/purchases system. See [`docs/architecture.md`](docs/architecture.md) for the stack, domain model, and phase status.

## Local setup

### Backend (Django)

```bash
cd backend
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash; use venv\Scripts\activate.bat on cmd
pip install -r requirements.txt
python manage.py migrate
python manage.py bootstrap_coa      # creates the default chart of accounts
python manage.py bootstrap_groups   # creates Owner/Accountant/Sales/Warehouse RBAC groups
python manage.py createsuperuser
python manage.py runserver 8000
```

Copy `.env.example` to `.env` to override defaults (SECRET_KEY, DATABASE_URL, etc.). Without a `DATABASE_URL`, it uses local SQLite — no Postgres/Docker install required for dev.

### Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Visit http://localhost:3000 — API calls are proxied to the Django backend on port 8000 (see `next.config.ts`).

## Repository layout

- `backend/` — Django + DRF API (`apps/` per module: coa, parties, banking, inventory, sales, purchases, payments, reports; `services/posting.py` holds the atomic ledger-posting logic)
- `frontend/` — Next.js PWA
