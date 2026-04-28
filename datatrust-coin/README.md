# DataTrust Coin (DTC) – Dataset Marketplace Module

A complete user-data-collection and dataset-marketplace system built on
blockchain-style token rewards. Users securely upload and monetize
anonymized datasets while companies browse, preview, and purchase
aggregated research data.

---

## Features

- **User Registration & Login** – JWT-based auth with bcrypt password
  hashing. Supports individual users and company accounts.
- **Multi-Format Upload** – CSV file, JSON file, and manual JSON form
  input.
- **Automatic PII Anonymization** – Names, emails, phone numbers,
  addresses, SSNs, and other personal identifiers are stripped before
  storage.
- **Token Rewards** – Users earn DTC tokens proportional to the number
  of records they contribute (default: 0.5 DTC per record).
- **Dashboard** – View upload history, record counts, and accumulated
  token rewards.
- **Dataset Marketplace** – Companies browse datasets by category,
  preview sample records, and purchase datasets with DTC tokens.
- **Aggregated Datasets** – Admin/company users can merge all datasets
  in a category into a single downloadable file.
- **Download** – Purchased datasets are downloadable as CSV or JSON.

## Architecture

```
datatrust-coin/
├── backend/
│   ├── api/                  # FastAPI routers + Pydantic schemas
│   │   ├── auth_routes.py    # /api/auth/register, /api/auth/login
│   │   ├── dataset_routes.py # /api/datasets/* (upload, list, preview, download)
│   │   ├── marketplace_routes.py # /api/marketplace/* (browse, purchase, aggregate)
│   │   ├── deps.py           # Shared dependencies (current-user)
│   │   └── schemas.py        # Request / response models
│   ├── models/               # SQLAlchemy ORM models
│   │   ├── user.py           # User account
│   │   └── dataset.py        # Dataset + Purchase
│   ├── services/
│   │   └── dataset_service.py # Upload processing, aggregation
│   ├── utils/
│   │   ├── auth.py           # JWT + password helpers
│   │   ├── anonymizer.py     # PII field detection & removal
│   │   └── parser.py         # CSV / JSON file parser
│   ├── config.py             # Env-based settings
│   ├── database.py           # Async SQLAlchemy engine
│   └── main.py               # FastAPI entrypoint
├── frontend/
│   ├── index.html            # SPA (dashboard, upload, marketplace)
│   └── static/
│       ├── css/app.css
│       └── js/app.js
├── storage/datasets/         # Processed dataset files (gitignored)
├── scripts/
│   ├── run_dev.sh            # One-command dev launcher
│   └── seed_demo.py          # Seed demo users + sample data
├── requirements.txt
├── .env.example
└── README.md                 # This file
```

## Quick Start

Requires **Python 3.10+**.

```bash
cd datatrust-coin

# Option A – use the launcher script:
./scripts/run_dev.sh

# Option B – manual setup:
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --host 0.0.0.0 --port 8001 --reload
```

Open **http://localhost:8001/dtc** for the dashboard, or
**http://localhost:8001/docs** for the interactive API docs.

### Seed Demo Data

```bash
cd datatrust-coin
source .venv/bin/activate
python scripts/seed_demo.py
```

This creates two demo accounts:

| Username | Password | Type |
|---|---|---|
| `alice` | `password123` | Individual user |
| `acme_research` | `company123` | Company account |

…and a sample "Workforce Demographics" dataset.

## Environment Variables

Copy `.env.example` to `.env`:

| Variable | Default | Purpose |
|---|---|---|
| `DTC_DATABASE_URL` | `sqlite+aiosqlite:///./dtc.db` | Async DB URL |
| `DTC_SECRET_KEY` | `change-me-in-production` | JWT signing key |
| `DTC_TOKEN_EXPIRE_MIN` | `1440` | Token expiry (minutes) |
| `DTC_ALLOWED_ORIGINS` | `*` | CORS origins |
| `DTC_TOKENS_PER_RECORD` | `0.5` | Token reward per record |

## API Reference

Full OpenAPI docs at `/docs` and `/redoc`.

### Auth

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/auth/register` | Create account |
| `POST` | `/api/auth/login` | Get JWT token |

### Datasets

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/datasets/upload` | Upload CSV/JSON file |
| `POST` | `/api/datasets/manual` | Submit manual records |
| `GET`  | `/api/datasets/mine` | List user's datasets |
| `GET`  | `/api/datasets/stats` | User upload statistics |
| `GET`  | `/api/datasets/{id}` | Get dataset metadata |
| `GET`  | `/api/datasets/{id}/preview` | Preview sample records |
| `GET`  | `/api/datasets/{id}/download` | Download full dataset |

### Marketplace

| Method | Path | Description |
|---|---|---|
| `GET`  | `/api/marketplace/datasets` | Browse all datasets |
| `GET`  | `/api/marketplace/categories` | List categories + counts |
| `POST` | `/api/marketplace/purchase` | Purchase a dataset |
| `POST` | `/api/marketplace/aggregate` | Build aggregated dataset |

### Health

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Service liveness check |

## Anonymization

The following field names are automatically detected and removed during
upload processing:

> name, first_name, last_name, full_name, email, e-mail, email_address,
> phone, phone_number, mobile, telephone, address, street, city, zip,
> zipcode, postal_code, ssn, social_security, passport, driver_license

Field matching is case-insensitive and normalizes separators
(`-`, `_`, spaces).

## Technology Stack

- **Backend:** Python 3.10+, FastAPI, SQLAlchemy (async), Pydantic v2
- **Database:** SQLite (via aiosqlite) – swap `DTC_DATABASE_URL` for
  PostgreSQL in production
- **Auth:** JWT (python-jose) + bcrypt (passlib)
- **Frontend:** HTML5, Tailwind CSS (CDN), Vanilla JavaScript
- **Storage:** Local filesystem (`storage/datasets/`) – swap for S3 in
  production
