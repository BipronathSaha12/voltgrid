# VoltGrid - Hardware & Electronics E-Commerce Platform

[![System Architecture](https://img.shields.io/badge/Architecture-DRF%20API%20%2B%20React%20SPA-0F172A?style=flat-square)](#architecture-note)
[![Backend](https://img.shields.io/badge/Backend-Django%205%20%7C%20DRF-0F766E?style=flat-square)](#3-command-local-quickstart-sqlite--locmemcache)
[![Frontend](https://img.shields.io/badge/Frontend-React%2018%20%7C%20Vite%20%7C%20Tailwind%20CSS-0284C7?style=flat-square)](#3-command-local-quickstart-sqlite--locmemcache)
[![Database](https://img.shields.io/badge/Database-SQLite%20(Local)%20%7C%20PostgreSQL%2016-336791?style=flat-square)](#optional-production-configuration-postgresql--redis)
[![Payment](https://img.shields.io/badge/Payments-Stripe%20Checkout-6366F1?style=flat-square)](#stripe-checkout--oversell-protection)
[![License](https://img.shields.io/badge/License-MIT-475569?style=flat-square)](LICENSE)

**VoltGrid** is a single-vendor electronics and hardware e-commerce platform built with Django 5, Django REST Framework, Stripe Checkout, and a React 18 + Vite + Tailwind CSS frontend.

---

## Architecture Note

VoltGrid uses a **decoupled Django REST Framework (DRF) API + React/Vite Single-Page Application (SPA)** rather than server-rendered Django Templates:
- **Interactive Client Experience:** Live cart quantity capping, instant catalog filtering/pagination, and JWT-authenticated session state stay responsive without full-page reloads.
- **Clean Separation of Concerns:** React handles storefront presentation and routing, while Django enforces all authoritative business rules — server-side pricing, atomic `select_for_update()` inventory locking, Stripe signature verification, and automatic oversell refunds.
- **Deployability & Extensibility:** A typed JSON REST API works uniformly across web, mobile, or future third-party consumers, and allows the static Vite bundle and Django API to scale or deploy independently.

---

## Feature Scope: Core Brief vs. Optional / Extended

### Core Brief Features
- **Product Catalog & Search:** Categorized hardware catalog (`PAGE_SIZE = 12`), category/stock/price filtering, ordering, and case-insensitive search.
- **Authentication:** JWT registration, login, token rotation, logout blacklisting, and user profile retrieval (`/api/auth/...`).
- **Persistent Cart:** Authenticated cart CRUD with live stock validation and constant-query (`<= 3` SQL queries) `Prefetch` serialization.
- **Hardened Stripe Checkout & Fulfillment:**
  - Orders are created as `Pending` with server-computed totals; Stripe Checkout sessions are created outside DB row locks.
  - Fulfillment runs inside `@transaction.atomic` with deterministic `select_for_update()` row locks, verifies `amount_total` and `currency`, checks `product.stock >= item.quantity` across **all** line items before deducting any stock, and clears the cart only after successful fulfillment.
  - **Automatic Oversell Refund:** If stock becomes insufficient before payment confirmation, no stock is deducted, the cart is preserved, `stripe.Refund.create(...)` issues a full idempotent refund (`Refunded`), or flags the order as `Oversold Needs Refund` (`needs_manual_review=True`) for Django Admin if the Stripe API call fails.
  - **Abandoned Checkout Lifecycle:** `checkout.session.expired` webhooks idempotently transition `Pending` orders to `Expired` (with `prune_stale_records` as a scheduled fallback).
- **Vendor Admin (`/admin/`):** Manage categories, products, carts, orders (including oversell/refund flags and audit notes), and deduplicated Stripe webhook events.

### Optional / Extended Features
- **Payment Slips & Cart History:** Printable and downloadable self-contained HTML receipts (`voltgrid-payment-slip-<id>.html`) with backend download timestamp tracking (`receipt_downloaded_at`) and persistent purchase history on `/cart`.
- **High-Scale Catalog Load Testing:** Optional bulk seeding (`python manage.py seed_products --count 5050`) and PostgreSQL `pg_trgm` GIN trigram search indexes.
- **Production Infrastructure:** Optional `PostgreSQL` (`DATABASE_URL`), `RedisCache` (`REDIS_URL`), WhiteNoise static serving, and `gunicorn` / Vercel configs.

---

## 3-Command Local Quickstart (SQLite + `LocMemCache`)

VoltGrid runs out-of-the-box locally using **SQLite**, **`LocMemCache`**, and on-the-fly **Pillow placeholder images** — no PostgreSQL, Redis, or live Stripe account required.

```bash
# 1. Configure backend environment, run migrations, and seed 20 products + test users
cd backend && cp .env.example .env && python manage.py migrate && python manage.py seed_products

# 2. Start the Django API server (http://localhost:8000)
python manage.py runserver 8000

# 3. In a second terminal, install frontend dependencies and start Vite (http://localhost:5173)
cd frontend && npm install && npm run dev
```

> **Windows PowerShell tip:** Use `Copy-Item .env.example .env` instead of `cp .env.example .env`, and activate your virtual environment (e.g., `.\venv\Scripts\Activate.ps1`) after installing `pip install -r requirements.txt`.
>
> **Important:** `SECRET_KEY` is required by `voltgrid/settings.py` (missing or empty `SECRET_KEY` raises `ImproperlyConfigured`), and `DEBUG` defaults to `False`. Replace `SECRET_KEY` in `backend/.env` with a strong random value for any non-local environment.

### Default Seeded Accounts & Data
`python manage.py seed_products` (or `seed_store`) seeds **20 realistic hardware products** across 5 categories, generates lightweight Pillow JPEG placeholders locally in `backend/media/products/` (ignored by Git) when missing, and creates:
- **Admin (`/admin/`):** `admin` / `AdminPass123!`
- **Customer:** `customer` / `CustomerPass123!`

For load testing, pass `--count`:
```bash
python manage.py seed_products --count 5050
```

---

## Zero-Dependency Testing & CI

The entire test suite runs out-of-the-box using an **in-memory SQLite database (`:memory:`)**, **`LocMemCache`**, an explicit test-only `SECRET_KEY` in `voltgrid/test_settings.py`, and **mocked Stripe API calls** — zero running Postgres, Redis, or Stripe services required.

```bash
cd backend
python manage.py test --verbosity 2
```

Continuous Integration in [.github/workflows/ci.yml](.github/workflows/ci.yml) runs `python manage.py check`, `python manage.py test --verbosity 2`, and `npm run build` in `frontend/` on every push and pull request to `main` / `master`.

---

## Stripe Checkout & Oversell Protection

1. **Checkout (`POST /api/orders/checkout/`):** Validates live cart inventory, builds Stripe Checkout line items outside DB locks, re-validates stock under `select_for_update()`, and creates a `Pending` order.
2. **Webhook (`POST /api/orders/webhook/stripe/`) & Session Verification (`POST /api/orders/verify-session/`):**
   - Verifies Stripe cryptographic signatures and deduplicates events via `ProcessedStripeEvent`.
   - `checkout.session.completed` runs `fulfill_paid_order()` atomically: verifies `currency` and `amount_total`, verifies `product.stock >= item.quantity` across all order items, deducts stock, marks `Paid`, and clears the cart — or issues an automatic idempotent `stripe.Refund.create(...)` (`Refunded` / `Oversold Needs Refund`) without touching stock or cart if an item was oversold.
   - `checkout.session.expired` transitions `Pending` orders to `Expired` idempotently.
   - `payment_intent.payment_failed` and `checkout.session.async_payment_failed` transition `Pending` orders to `Failed`.

### Local Stripe Webhook Forwarding (Optional)
```powershell
.\backend\scripts\start_stripe_webhook.ps1
```
Copy the printed `whsec_...` signing secret into `STRIPE_WEBHOOK_SECRET` in `backend/.env` and restart Django.

---

## Scheduled Maintenance (`prune_stale_records`)

Webhooks handle normal session expiration (`checkout.session.expired`), while `prune_stale_records` acts as a fallback command to expire older abandoned `Pending` orders, prune historical `ProcessedStripeEvent` rows, and flush expired JWT blacklist entries:

```bash
python manage.py prune_stale_records --pending-hours 24 --webhook-days 90
```

Preview without modifying data using `--dry-run`.

### Recommended Cron Schedule (Daily at 02:00 UTC)
```cron
0 2 * * * cd /path/to/voltgrid/backend && /path/to/voltgrid/backend/venv/bin/python manage.py prune_stale_records --pending-hours 24 --webhook-days 90 >> /var/log/voltgrid-prune.log 2>&1
```

---

## Optional Production Configuration (PostgreSQL & Redis)

- **PostgreSQL:** Set `DATABASE_URL=postgresql://...` (or `DB_ENGINE=django.db.backends.postgresql` + `DB_*` credentials) in `backend/.env`. Migration `catalog.0004` automatically applies `pg_trgm` GIN trigram search indexes on PostgreSQL while acting as a safe no-op on SQLite.
- **Redis Cache:** Set `REDIS_URL=redis://...` in `backend/.env` to switch `CACHES['default']` from `LocMemCache` to `django.core.cache.backends.redis.RedisCache`.
- **Production WSGI & Frontend Bundle:**
  ```bash
  # Backend
  gunicorn voltgrid.wsgi:application --bind 0.0.0.0:8000 --workers 4 --timeout 30
  # Frontend
  cd frontend && npm run build
  ```

---

## API Endpoints Overview

| Area | Endpoint | Method(s) | Auth |
| :--- | :--- | :--- | :--- |
| Health | `/api/health/` | `GET` | Public |
| Auth | `/api/auth/register/`, `/api/auth/login/` | `POST` | Public (`5/min` throttle) |
| Auth | `/api/auth/token/refresh/` | `POST` | Public |
| Auth | `/api/auth/logout/`, `/api/auth/me/` | `POST` / `GET` | Bearer JWT |
| Catalog | `/api/categories/`, `/api/products/`, `/api/products/<slug>/` | `GET` | Public |
| Cart | `/api/cart/`, `/api/cart/items/`, `/api/cart/items/<id>/`, `/api/cart/clear/` | `GET` / `POST` / `PATCH` / `DELETE` | Bearer JWT |
| Orders | `/api/orders/checkout/` | `POST` | Bearer JWT (`30/min` throttle) |
| Orders | `/api/orders/verify-session/`, `/api/orders/<uuid:pk>/cancel/`, `/api/orders/<uuid:pk>/record-slip-download/` | `POST` | Bearer JWT |
| Orders | `/api/orders/`, `/api/orders/<uuid:pk>/` | `GET` | Bearer JWT |
| Webhook | `/api/orders/webhook/stripe/` | `POST` | Stripe Signature |

---

## License

Released under the [MIT License](LICENSE).
