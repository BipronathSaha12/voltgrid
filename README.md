# VoltGrid - Single-Vendor Electronics & Gadgets E-Commerce Platform

[![System Architecture](https://img.shields.io/badge/Architecture-Decoupled%20REST-0F172A?style=flat-square)](#architecture)
[![Backend](https://img.shields.io/badge/Backend-Django%205%20%7C%20DRF-0F766E?style=flat-square)](#backend-setup)
[![Frontend](https://img.shields.io/badge/Frontend-React%2018%20%7C%20Vite%20%7C%20Tailwind%20CSS-0284C7?style=flat-square)](#frontend-setup)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%2016-336791?style=flat-square)](#postgresql-configuration)
[![Payment](https://img.shields.io/badge/Payments-Stripe%20Checkout%20Sandbox-6366F1?style=flat-square)](#stripe-checkout-sandbox-walkthrough)
[![Tests](https://img.shields.io/badge/Tests-35%2F35%20Passing%20(100%25)-059669?style=flat-square)](#automated-testing--security-auditing)

**VoltGrid** is an institutional, production-grade single-vendor e-commerce platform engineered specifically for high-reliability electronics and gadget retail. The platform enforces strict financial and inventory integrity: prices are derived exclusively from PostgreSQL database snapshots, inventory is decremented with atomic row-level locks, orders are fulfilled via cryptographically verified Stripe Webhooks or authenticated session verification, and tokens are protected via SimpleJWT blacklist revocation.

---

## Architecture & Directory Layout

```
VoltGrid/
├── .gitignore                   # Rigorous root exclusion rules (.env, venv, node_modules, dist)
├── README.md                    # System manual & operational runbook
├── docs/                        # Complete technical & functional specifications
│   ├── prd.md                   # Product Requirements Document
│   ├── trd.md                   # Technical Requirements Document
│   ├── backend.md               # Backend API & Architecture Blueprint
│   ├── frontend.md              # Frontend Design System & Contexts
│   ├── payment.md               # Stripe Lifecycle & Fulfillment Specification
│   └── security.md              # Threat Model & OWASP Mitigation Matrix
├── backend/                     # Python 3 + Django 5 + DRF Backend
│   ├── .env.example             # Safe template with placeholder secrets
│   ├── requirements.txt         # Pinned production Python dependencies
│   ├── manage.py                # Django CLI entrypoint
│   ├── voltgrid/                # Project root settings, URLs, WSGI/ASGI
│   ├── accounts/                # JWT Auth, Blacklist, Scoped Throttling, User Profiles
│   ├── catalog/                 # Categories, Products, Custom Management Commands
│   ├── cart/                    # Persistent User Cart, Live Stock Capping
│   ├── orders/                  # Order Snapshot, Atomic Fulfillment, Stripe Webhooks
│   ├── media/products/          # Verified product photography for Django ImageField
│   └── scripts/                 # Automated gadget image acquisition & verification
└── frontend/                    # React 18 + Vite + Tailwind CSS Storefront
    ├── .env.example             # Frontend environment template
    ├── package.json             # Pinned frontend dependencies
    ├── vite.config.js           # Vite bundle configuration
    ├── tailwind.config.js       # Slate/white design system tokens
    ├── public/assets/products/  # High-res static fallback gadget assets
    └── src/
        ├── components/          # Navbar, Footer, ProtectedRoute, ProductCard, StockBadge
        ├── context/             # AuthContext (JWT) & CartContext (Cart sync)
        ├── pages/               # Home, ProductDetail, Cart, Checkout, Success, Cancel, Orders
        └── services/            # Axios instance with silent JWT refresh interceptor
```

---

## 1. Prerequisites

Ensure the following runtimes are installed on your workstation:
- **Python:** `3.10` or higher (`python --version`)
- **Node.js:** `v18.0.0` or higher (`node --version`) and `npm` (`npm --version`)
- **PostgreSQL:** `15` or `16` (`psql --version`) running locally on port `5432`

---

## 2. PostgreSQL Configuration

1. Connect to PostgreSQL and create the dedicated database:
   ```bash
   psql -U postgres -c "CREATE DATABASE voltgrid;"
   ```
2. Verify the database was created:
   ```bash
   psql -U postgres -c "\l"
   ```

---

## 3. Backend Setup & Seeding

### Step 3.1: Create Isolated Virtual Environment
```bash
cd backend
python -m venv venv
```

Activate the virtual environment:
- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Windows (Command Prompt):**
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
Ensure your database credentials in `backend/.env` match your local PostgreSQL service:
```env
DEBUG=True
SECRET_KEY=dev-secret-key-voltgrid-9473821049281039841029384019283019283
ALLOWED_HOSTS=localhost,127.0.0.1

DB_ENGINE=django.db.backends.postgresql
DB_NAME=voltgrid
DB_USER=postgres
DB_PASSWORD=
DB_HOST=127.0.0.1
DB_PORT=5432

CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

STRIPE_PUBLIC_KEY=pk_test_placeholder_key_for_voltgrid_sandbox
STRIPE_SECRET_KEY=sk_test_placeholder_key_for_voltgrid_sandbox
STRIPE_WEBHOOK_SECRET=whsec_placeholder_webhook_secret_for_local_testing
STRIPE_ALLOW_SIMULATION=False

FRONTEND_URL=http://localhost:5173
```

### Step 3.4: Run Database Migrations
```bash
python manage.py migrate
```

### Step 3.5: Execute Automated Seeding & Image Acquisition
VoltGrid includes an automated script that fetches real, clean product photography for 15 gadgets across 5 hardware categories, verifies each image using `Pillow`, normalizes dimensions and file sizes under 2MB, stores copies in both backend and frontend directories, and seeds PostgreSQL:
```bash
python manage.py seed_store
```

The command will automatically:
- Seed 5 Categories:
  1. **Smartwatches & Wearables**
  2. **Headsets & Audio**
  3. **Keyboards & Input**
  4. **Power & Charging**
  5. **Accessories**
- Seed 15 Products with attached images, including **2 seeded out-of-stock items** (`Chrono AMOLED Smartwatch` and `65W Multi-Port GaN Charger`) for immediate verification of stock badges and purchase-blocking logic.
- Create default administrative and customer test credentials:
  - **Superuser (Admin):** `username: admin` | `password: AdminPass123!`
  - **Customer:** `username: customer` | `password: CustomerPass123!`

### Step 3.6: Start Backend Server
```bash
python manage.py runserver 8000
```
Backend API will be accessible at: `http://localhost:8000/api/`  
Django Admin back-office will be accessible at: `http://localhost:8000/admin/`

---

## 4. Frontend Setup

### Step 4.1: Install Node Dependencies
Open a second terminal window and navigate to `frontend/`:
```bash
cd frontend
npm install
```

### Step 4.2: Configure Environment
Copy `frontend/.env.example` to `frontend/.env`:
```bash
cp .env.example .env
```
Contents of `frontend/.env`:
```env
VITE_API_BASE_URL=http://localhost:8000/api
```

### Step 4.3: Start Vite Dev Server
```bash
npm run dev
```
Open your browser at: `http://localhost:5173`

### Step 4.4: Verify Production Build
```bash
npm run build
```
Vite transforms and bundles all assets into `frontend/dist/` with zero warnings.

---

## 5. Automated Testing & Security Auditing

VoltGrid includes an automated test suite with 35 tests validating:
1. **Authentication & Token Blacklisting:** Registration validation, Django password validators, login JWT generation, token rotation, replay rejection, cross-user logout protection, and logout blacklist revocation.
2. **Catalog & Health Security:** Public read-only access, category filtering, search, in-stock filtering, rejection of unauthorized mutations, and database health check (`/api/health/`).
3. **Cart Stock & IDOR Isolation:** Capping quantities at live inventory, invalid ID rejection, rejection of out-of-stock items (`stock = 0`), and cross-user isolation.
4. **Checkout & Stripe Integrity:** Server-side price enforcement, fail-closed payment gateway handling when `DEBUG=False`, `amount_total` and currency verification, atomic stock reduction upon fulfillment, cryptographic webhook signature validation, duplicate webhook idempotency, expired session handling, and pending order cancellation without inventory loss.

Run the full test suite:
```bash
cd backend
python manage.py test
```
Result:
```
Ran 35 tests in 88.887s
OK
```

---

## 6. Stripe Checkout Sandbox Walkthrough

### 6.1 Testing Checkout with Official Test Card
1. Open `http://localhost:5173/` in your browser.
2. Sign in with the seeded customer credentials (`customer` / `CustomerPass123!`) or register a new account.
3. Browse the hardware catalog and add in-stock items (e.g. *Titanium Smartwatch Ultra* or *Studio ANC Headset*) to your cart.
4. Attempt to add an out-of-stock item (e.g. *Chrono AMOLED Smartwatch* or *65W Multi-Port GaN Charger*): observe the "OUT OF STOCK" badge and disabled button.
5. Navigate to `/cart`, adjust quantities, and click **Proceed to Checkout**.
6. Fill in the validated recipient shipping details on `/checkout` and click **Pay with Stripe**.
7. When redirected to the Stripe Checkout page, enter the standard sandbox credentials:
   - **Card Number:** `4242 4242 4242 4242`
   - **Expiration:** Any future date (e.g. `12/30`)
   - **CVC:** Any 3 digits (e.g. `123`)
   - **ZIP / Postal:** Any valid code (e.g. `90210`)
8. Upon successful payment, Stripe redirects to `/payment/success?session_id=...`.
9. The frontend calls `/api/orders/verify-session/`: the order is verified as `Paid`, inventory is decremented atomically in PostgreSQL, the cart is cleared, and an itemized invoice snapshot is displayed.
10. Navigate to `/orders` to view your customer order history table.

### 6.2 Testing Webhooks via Stripe CLI (Optional Local Webhook Forwarding)
To test live webhook delivery from Stripe to your local Django backend without administrator privileges:
1. Install Stripe CLI locally (either globally or into `backend/venv/Scripts/stripe.exe` from [Stripe CLI Releases](https://github.com/stripe/stripe-cli/releases)).
2. Log in with your Stripe test account (`stripe login`) or supply `STRIPE_SECRET_KEY` via `backend/.env`.
3. Start the webhook forwarder using the included helper script:
   ```powershell
   .\backend\scripts\start_stripe_webhook.ps1
   ```
   Or invoke Stripe CLI directly specifying the handled events:
   ```powershell
   .\backend\venv\Scripts\stripe.exe listen --events checkout.session.completed,checkout.session.expired,checkout.session.async_payment_failed,payment_intent.payment_failed --forward-to http://127.0.0.1:8000/api/orders/webhook/stripe/
   ```
4. Copy the webhook signing secret output by the CLI (`whsec_...`) into `STRIPE_WEBHOOK_SECRET` in `backend/.env` and restart Django.
5. Trigger test events in a separate terminal:
   ```powershell
   .\backend\venv\Scripts\stripe.exe trigger checkout.session.completed
   ```

---

## 7. Vendor Back-Office (Django Admin)

VoltGrid provides a customized store administration portal at `http://localhost:8000/admin/`:
- **Login Credentials:** `admin` / `AdminPass123!`
- **Catalog Management:**
  - Thumbnail previews for all hardware items rendered directly in the list table.
  - Real-time stock status indicators:
    - `IN STOCK (X)` in green
    - `LOW STOCK (<=5)` in amber
    - `OUT OF STOCK` in bold crimson badge
  - Search by product title, slug, description, or parent category.
- **Order Management:**
  - Itemized `OrderItemInline` showing product snapshots, unit price at purchase time, quantity, and line subtotals.
  - Payment status badges (`Paid`, `Pending`, `Failed`).
  - Read-only audit fields: Order UUID, Stripe Checkout Session ID, and Payment Intent ID.
- **Token Blacklist:**
  - View revoked outstanding JWT tokens in the SimpleJWT blacklist table.

---

## 8. Security Highlights & Zero-Leak Guarantee

- **Zero Hardcoded Secrets:** No live API keys or passwords are committed to the repository. All configuration is read via `django-environ` and Vite environment variables.
- **Defense in Depth:**
  - Scoped rate throttling (5 req/min on auth, 30 req/min on checkout).
  - PostgreSQL row-level locks (`select_for_update`) during checkout and fulfillment.
  - Token blacklisting upon logout (`/api/auth/logout/`).
  - Cryptographic Stripe webhook signature verification (`stripe.Webhook.construct_event`).
  - Strict Object-Level Authorization (IDOR prevention) on cart and order endpoints.
