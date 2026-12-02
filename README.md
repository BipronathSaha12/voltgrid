# VoltGrid - Hardware & Electronics E-Commerce Platform

[![System Architecture](https://img.shields.io/badge/Architecture-Decoupled%20REST-0F172A?style=flat-square)](#architecture--directory-layout)
[![Backend](https://img.shields.io/badge/Backend-Django%205%20%7C%20DRF-0F766E?style=flat-square)](#3-backend-setup--seeding)
[![Frontend](https://img.shields.io/badge/Frontend-React%2018%20%7C%20Vite%20%7C%20Tailwind%20CSS-0284C7?style=flat-square)](#4-frontend-setup)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%2016-336791?style=flat-square)](#2-postgresql-configuration)
[![Payment](https://img.shields.io/badge/Payments-Stripe%20Checkout-6366F1?style=flat-square)](#6-stripe-checkout-sandbox-walkthrough)
[![Tests](https://img.shields.io/badge/Tests-48%2F48%20Passing-059669?style=flat-square)](#5-automated-testing--verification)
[![License](https://img.shields.io/badge/License-MIT-475569?style=flat-square)](LICENSE)

**VoltGrid** is a single-vendor electronics and hardware e-commerce platform built with Django 5, Django REST Framework, PostgreSQL 16, Stripe Checkout, and React 18 + Vite + Tailwind CSS. Prices and line-item totals are enforced exclusively on the server, checkout avoids holding database row locks across Stripe network I/O, fulfillment updates inventory atomically with deterministic `select_for_update()` locking and idempotent webhook processing, and customers receive persistent Cart History alongside printable and downloadable Payment Slips.

---

## Architecture & Directory Layout

```text
EPay/
├── .github/
│   └── workflows/ci.yml              # GitHub Actions: PostgreSQL 16 test suite & Vite build
├── .gitignore                        # Excludes .env secrets, venv, staticfiles, node_modules, dist
├── LICENSE                           # MIT License
├── README.md                         # Setup, API reference, Stripe walkthrough & admin guide
├── docs/                             # Technical & functional specifications
│   ├── prd.md                        # Product Requirements Document
│   ├── trd.md                        # Technical Requirements Document
│   ├── backend.md                    # Backend API & Architecture Blueprint
│   ├── frontend.md                   # Frontend Design System & Contexts
│   ├── payment.md                    # Stripe Lifecycle & Fulfillment Specification
│   └── security.md                   # Threat Model & OWASP Mitigation Matrix
├── backend/                          # Python 3 + Django 5 + DRF Backend
│   ├── .env.example                  # Safe environment template (secrets never committed)
│   ├── requirements.txt              # Backend dependencies (DRF, SimpleJWT, Stripe, WhiteNoise, Redis, Gunicorn)
│   ├── manage.py                     # Django CLI entrypoint
│   ├── voltgrid/                     # Settings, root URLs, WSGI/ASGI entrypoints
│   ├── accounts/                     # JWT Auth, Refresh Blacklist, User Upper Indexes
│   ├── catalog/                      # Categories, 5,050+ Products, GIN Trigram Search, `seed_store`
│   ├── cart/                         # Prefetched Persistent Cart, Live Stock Capping
│   ├── orders/                       # Non-blocking Stripe Checkout, Webhooks, Slip Tracking, `prune_stale_records`
│   ├── media/products/               # Verified hardware photography for Django ImageField
│   └── scripts/
│       ├── fetch_gadget_images.py    # Automated product image download & Pillow validation
│       └── start_stripe_webhook.ps1  # Local Stripe CLI webhook forwarding helper
└── frontend/                         # React 18 + Vite + Tailwind CSS Storefront
    ├── .env.example                  # Frontend environment template (`VITE_API_BASE_URL`)
    ├── package.json                  # Frontend dependencies
    ├── vite.config.js                # Vite build configuration
    ├── tailwind.config.js            # Tailwind design tokens
    ├── public/assets/products/       # Static product image fallbacks
    └── src/
        ├── components/               # Navbar, Footer, ProtectedRoute, ProductCard, StockBadge, Skeleton
        ├── context/                  # AuthContext (JWT refresh) & CartContext (live cart sync)
        ├── pages/                    # Home, ProductDetail, Cart (+ History), Checkout, Success, Cancel, Orders
        ├── services/                 # Axios API client & domain services (`auth`, `catalog`, `cart`, `order`)
        └── utils/
            ├── paymentSlip.js        # Standalone HTML Payment Slip generator, download tracker & print iframe
            └── url.js                # API, media & Django Admin URL helpers
```

---

## 1. Prerequisites

Ensure the following tools are installed:
- **Python:** `3.10+` (`python --version`; tested with Python `3.14` locally and `3.12` in CI)
- **Node.js:** `18+` (`node --version` & `npm --version`; tested with Node `20` in CI)
- **PostgreSQL:** `15` or `16` running locally on port `5432`

---

## 2. PostgreSQL Configuration

1. Create the PostgreSQL database:
   ```bash
   psql -U postgres -c "CREATE DATABASE voltgrid;"
   ```
2. Verify it exists:
   ```bash
   psql -U postgres -c "\l"
   ```

> **Note:** Migration `catalog.0004` enables the `pg_trgm` PostgreSQL extension (`TrigramExtension()`) for fast case-insensitive `GIN` substring search indexes. Ensure your database role has permission to create extensions in `voltgrid` (default for local `postgres` superuser).

---

## 3. Backend Setup & Seeding

### Step 3.1: Create & Activate Virtual Environment
```bash
cd backend
python -m venv venv
```
- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Windows (CMD):**
  ```cmd
  .\venv\Scripts\activate.bat
  ```
- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

### Step 3.2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 3.3: Configure Environment Variables
Copy `backend/.env.example` to `backend/.env`:
```bash
cp .env.example .env
```
Update `backend/.env` with your PostgreSQL and Stripe sandbox keys:
```env
DEBUG=True
SECRET_KEY=replace-with-random-secret-key
ALLOWED_HOSTS=localhost,127.0.0.1

DB_ENGINE=django.db.backends.postgresql
DB_NAME=voltgrid
DB_USER=postgres
DB_PASSWORD=
DB_HOST=127.0.0.1
DB_PORT=5432
DB_CONN_MAX_AGE=60
DB_CONN_HEALTH_CHECKS=True
DB_DISABLE_SERVER_SIDE_CURSORS=False

REDIS_URL=
SERVE_MEDIA_FILES=True
USE_X_FORWARDED_HOST=False
DRF_NUM_PROXIES=0

CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

STRIPE_PUBLIC_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_ALLOW_SIMULATION=False

FRONTEND_URL=http://localhost:5173
```

### Step 3.4: Run Migrations & Collect Static Files
```bash
python manage.py migrate
python manage.py collectstatic --noinput
```

### Step 3.5: Seed Catalog (`5,050` Products Across 5 Categories)
Run the idempotent store seeder:
```bash
python manage.py seed_store
```
*(Optional: pass `--count N`, e.g. `python manage.py seed_store --count 100`, for a smaller local dataset.)*

`seed_store` automatically performs:
- **Image verification:** Ensures verified gadget photos exist in `backend/media/products/`.
- **Categories (5):** `Smartwatches & Wearables`, `Headsets & Audio`, `Keyboards & Input`, `Power & Charging`, and `Accessories`.
- **Catalog (`5,050` products by default):** Seeds the 15 flagship items plus `5,035` serialized hardware SKUs (`VG-XXXXX`) using batch `bulk_create`, including out-of-stock (`stock = 0`) and low-stock items for badge verification.
- **Seeded local test accounts (when not already present):**
  - **Superuser (Admin):** `username: admin` | `password: AdminPass123!`
  - **Customer:** `username: customer` | `password: CustomerPass123!`

### Step 3.6: Start Backend Server
- **Development:**
  ```bash
  python manage.py runserver 8000
  ```
- **Production (Linux WSGI behind Nginx/CDN):**
  ```bash
  gunicorn voltgrid.wsgi:application --bind 0.0.0.0:8000 --workers 4 --timeout 30
  ```

Endpoints:
- **API Base:** `http://localhost:8000/api/`
- **Django Admin:** `http://localhost:8000/admin/`
- **Health Check:** `http://localhost:8000/api/health/`

---

## 4. Frontend Setup

### Step 4.1: Install Dependencies & Configure Environment
Open a second terminal in `frontend/`:
```bash
cd frontend
npm install
cp .env.example .env
```
`frontend/.env`:
```env
VITE_API_BASE_URL=http://localhost:8000/api
```

### Step 4.2: Start Dev Server & Verify Build
```bash
npm run dev
```
Open `http://localhost:5173` in your browser.

To generate the production bundle in `frontend/dist/`:
```bash
npm run build
```

---

## 5. Automated Testing & Verification

VoltGrid includes **48 automated tests** across `accounts`, `catalog`, `cart`, and `orders`:
- **Accounts:** Registration validation, case-insensitive duplicate blocking (`auth_user_upper_username_idx`, `auth_user_upper_email_idx`), JWT login/rotation/replay protection, and refresh token blacklisting on logout.
- **Catalog:** Read-only enforcement, category caching & signal invalidation, deterministic pagination across bulk-created SKUs, PostgreSQL `pg_trgm` GIN trigram search indexes, idempotent `seed_store`, and `/api/health/`.
- **Cart:** Constant-query (`<= 3` SQL queries) cart serialization via `Prefetch`, live stock capping, out-of-stock rejection, and cross-user IDOR isolation.
- **Orders & Stripe:** Non-blocking Stripe Checkout session creation outside `transaction.atomic()`, mid-flight stock re-validation + session expiration, server-side pricing, `amount_total` & currency verification, cryptographic webhook signature checks, webhook idempotency, payment slip download recording (`record-slip-download/`), streaming CSV export, and `prune_stale_records`.

Run checks and tests from `backend/`:
```bash
python manage.py check
python manage.py test --verbosity 2
```
Latest verified run:
```text
Ran 48 tests in 45.394s
OK
```

Continuous Integration in [.github/workflows/ci.yml](.github/workflows/ci.yml) runs `manage.py check`, `manage.py test` against PostgreSQL 16, and `npm run build` on every push/PR to `main` or `master`.

---

## 6. Key Storefront Workflows & Stripe Checkout

### Storefront Navigation & Search
- Browse **5,050+ products** (`PAGE_SIZE = 12`) with windowed numeric pagination, direct **Go to** page jumping, category filtering, in-stock filtering, sorting (`Newest Arrivals`, `Price: Low to High`, `Price: High to Low`, `Alphabetical`), and indexed partial search.

### Stripe Checkout Sandbox Flow
1. Sign in (`customer` / `CustomerPass123!` or register an account) and add in-stock hardware to your cart.
2. Open `/cart` and click **Proceed to Checkout**.
3. Enter recipient shipping details on `/checkout` and submit to redirect to Stripe Checkout.
4. In Stripe Test Mode, use Stripe's official sandbox test card (`4242 4242 4242 4242`, any future expiry, any 3-digit CVC, valid ZIP such as `90210`).
5. Stripe redirects back to `/payment/success?session_id=...`, which verifies settlement via `POST /api/orders/verify-session/`, fulfills the order atomically, and clears the active cart.

### Cart History & Payment Slips
- **Always Visible History on `/cart`:** Even when your active cart is empty after checkout, `/cart` renders **Cart History & Completed Payments** showing `Payment Completed` badges for paid orders, itemized hardware links, totals, and `Slip Downloaded` timestamps.
- **Print & Download Slips:** Available directly on `/cart`, `/payment/success`, and `/orders/:id`:
  - **Print Slip:** Prints cleanly via print stylesheets (`@media print` / `print:hidden` hiding site navigation) or isolated print iframe on `/cart`.
  - **Download Slip:** Downloads a self-contained escaped HTML receipt (`voltgrid-payment-slip-<order_prefix>.html`) and calls `POST /api/orders/<uuid:pk>/record-slip-download/` to persist `Order.receipt_downloaded_at` in PostgreSQL.

### Local Stripe Webhook Forwarding
To forward live test webhooks to your local server without admin privileges:
1. Place Stripe CLI at `backend/venv/Scripts/stripe.exe` (or install globally).
2. Run the helper script from the repository root:
   ```powershell
   .\backend\scripts\start_stripe_webhook.ps1
   ```
3. Copy the printed signing secret (`whsec_...`) into `STRIPE_WEBHOOK_SECRET` inside `backend/.env` and restart Django.
4. Simulate webhook delivery from another terminal:
   ```powershell
   .\backend\venv\Scripts\stripe.exe trigger checkout.session.completed
   ```

---

## 7. API Endpoints Overview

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

## 8. Vendor Back-Office (`/admin/`) & Maintenance

Sign in at `http://localhost:8000/admin/` (`admin` / `AdminPass123!` after initial seeding):
- **Products (`Catalog > Products`):** Search across `name`, `slug`, `description`, and `category__name`; filter by `Category`, `Stock level` (`In stock`, `Low stock (1-5)`, `Out of stock`), and `is_active`; inline-edit `price`, `stock`, and `is_active` (`25` per page); or run bulk actions (`Restock selected products (+20 units)`, `Mark selected products Out of Stock (0)`, `Activate`, `Deactivate`).
- **Carts (`Cart > Carts`):** View live cart totals and edit line items via `raw_id_fields = ('product',)` lookup popups.
- **Orders & Slips (`Orders > Orders`):** Filter by `payment_status` and `Payment slip` (`Slip downloaded` / `Not yet downloaded`), inspect `OrderItemInline` snapshots and collapsible Stripe audit IDs, track `receipt_downloaded_at`, and export selected orders via streaming **`Export selected orders to CSV`**.
- **Stripe Events (`Orders > Processed stripe events`):** Inspect deduplicated webhook events (`show_full_result_count = False` and `date_hierarchy = 'processed_at'`).

### Scheduled Database Maintenance
Run daily in production (via cron / Task Scheduler) to expire stale `Pending` orders, prune old `ProcessedStripeEvent` records, and flush expired JWT blacklist entries:
```bash
python manage.py prune_stale_records --pending-hours 24 --webhook-days 90
```
Use `--dry-run` to preview affected counts before applying changes.

---

## 9. Production Scaling & Security Highlights

- **Non-Blocking Checkout & Atomic Fulfillment:** Stripe Checkout session creation executes outside DB row locks (`select_for_update()`), while `fulfill_paid_order()` enforces atomic stock updates and payment amount/currency checks.
- **Database & Cache Readiness:** Configurable `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, PgBouncer `DISABLE_SERVER_SIDE_CURSORS`, optional shared `REDIS_URL` cache for cross-worker rate limiting & category caching, WhiteNoise + GZip static serving, and PostgreSQL GIN trigram / functional user indexes.
- **Secret Hygiene:** Live credentials are read solely from environment files excluded by `.gitignore`; `.env.example` contains safe placeholders only.

---

## 10. License

Released under the [MIT License]([LICENSE](https://github.com/BipronathSaha12/voltgrid/blob/main/LICENSE)).
