# VoltGrid - Technical Requirements Document (TRD)

## 1. System Architecture Overview
VoltGrid implements a decoupled **Django REST Framework (DRF) API + React/Vite Single-Page Application (SPA)** architecture. React handles storefront state and routing, while Django enforces authoritative pricing, JWT authentication, atomic `select_for_update()` inventory locking, and Stripe webhook verification.

```text
+-------------------------------------------------------------+
|                     Client Browser                          |
|  React 18 + Vite + Tailwind CSS + React Router v6 + Axios   |
+-------------------------------------------------------------+
                              |
                              | HTTP/HTTPS JSON (Bearer JWT)
                              v
+-------------------------------------------------------------+
|                     Django REST Backend                     |
|  - django-cors-headers, django-environ, django-filter       |
|  - djangorestframework-simplejwt (Token Blacklist)          |
|  - Modular Apps: accounts, catalog, cart, orders            |
|  - Scoped Throttling & LocMemCache / Optional RedisCache    |
+-------------------------------------------------------------+
            |                                    |
            | Django ORM                         | HTTPS / Webhooks
            v                                    v
+--------------------------+          +-----------------------+
|  SQLite (Local/Test) or  |          | Stripe API / Checkout |
|  PostgreSQL 16 (Prod)    |          | - Hosted Checkout     |
|  - Decimal Precision     |          | - Webhook Signatures  |
|  - select_for_update()   |          | - Idempotent Refunds  |
+--------------------------+          +-----------------------+
```

---

## 2. Technology Stack & Runtime Specifications

### 2.1 Backend Runtime
- **Language:** Python 3.10+ (tested on Python 3.12 in CI and 3.14 locally)
- **Web Framework:** Django 5.x / Django REST Framework (DRF) 3.14+
- **Authentication:** `djangorestframework-simplejwt` with `rest_framework_simplejwt.token_blacklist`
- **Database Drivers:** Built-in `sqlite3` (local & `:memory:` test default); `psycopg2-binary` (optional PostgreSQL / Neon)
- **Caching:** `LocMemCache` by default; `django.core.cache.backends.redis.RedisCache` (`redis>=5.0.0`) when `REDIS_URL` is configured
- **Filtering & CORS:** `django-filter`, `django-cors-headers`
- **Configuration & Static Serving:** `django-environ`, `whitenoise`, `gunicorn`
- **Image Processing:** `Pillow` (validation + local placeholder generation during seeding)
- **Payment Processing:** Official `stripe` Python SDK

### 2.2 Frontend Runtime
- **Build Tool:** Vite 6.x
- **Framework:** React 18
- **Routing:** React Router v6
- **Styling:** Tailwind CSS (slate palette, utility-first)
- **HTTP Client:** Axios with request/response interceptors and automatic JWT refresh
- **Icons:** `lucide-react`

### 2.3 Persistence Tier
- **Local & Test Default:** SQLite (`db.sqlite3` locally via `.env.example`, `:memory:` in `voltgrid/test_settings.py`).
- **Production Optional:** PostgreSQL 15/16 via `DATABASE_URL` or `DB_ENGINE=django.db.backends.postgresql`. Migration `catalog.0004` applies `pg_trgm` GIN trigram search indexes only when `connection.vendor == 'postgresql'`.
- **Transaction Isolation:** Explicit `transaction.atomic()` and `select_for_update()` for order creation, fulfillment, and webhook status transitions.

---

## 3. Database Schema Specifications

### 3.1 Category Table (`catalog_category`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | BigAutoField | Primary Key | Identifier |
| `name` | VARCHAR(100) | Unique, NOT NULL | Category name |
| `slug` | SlugField(120) | Unique, Index, NOT NULL | URL-safe slug |
| `description` | TEXT | Blank, Default `''` | Category description |
| `created_at` | DateTimeField | auto_now_add=True | Creation timestamp |

### 3.2 Product Table (`catalog_product`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | BigAutoField | Primary Key | Identifier |
| `category_id` | BigInteger | FK(Category) on_delete=PROTECT | Parent category |
| `name` | VARCHAR(255) | NOT NULL | Product title |
| `slug` | SlugField(255) | Unique, Index, NOT NULL | URL-safe slug |
| `description` | TEXT | NOT NULL | Specifications & overview |
| `price` | Decimal(10,2) | CheckConstraint(price >= 0.01), Index | Unit retail price in USD |
| `stock` | PositiveIntegerField | Default=0, Index, NOT NULL | Available inventory units |
| `image` | ImageField | upload_to="products/", NOT NULL | Product image |
| `is_active` | BooleanField | Default=True, Index, NOT NULL | Catalog visibility flag |
| `created_at` | DateTimeField | auto_now_add=True, Index | Creation timestamp |
| `updated_at` | DateTimeField | auto_now=True | Last modified timestamp |

### 3.3 Cart & CartItem Tables (`cart_cart`, `cart_cartitem`)
- `Cart`: 1-to-1 relationship with `User`. Tracks `created_at` and `updated_at`.
- `CartItem`: Foreign keys to `Cart` (CASCADE) and `Product` (CASCADE). `PositiveIntegerField` `quantity` with `CheckConstraint(quantity >= 1)`. Unique constraint on `['cart', 'product']`.

### 3.4 Order & OrderItem Tables (`orders_order`, `orders_orderitem`)
- `Order`:
  - `id`: UUID Primary Key (`uuid.uuid4`)
  - `user`: Foreign Key to `User` (`on_delete=CASCADE`)
  - `full_name`, `address`, `city`, `postal_code`, `phone`: Shipping fields
  - `total_amount`: `Decimal(10, 2)` with `CheckConstraint(total_amount >= 0)`
  - `payment_status`: `CharField(max_length=32)` (`Pending`, `Paid`, `Failed`, `Expired`, `Refunded`, `Oversold Needs Refund`), default=`Pending`
  - `stripe_checkout_session_id`: `VARCHAR(255)`, unique, null=True, blank=True
  - `stripe_payment_intent_id`: `VARCHAR(255)`, null=True, blank=True
  - `stripe_refund_id`: `VARCHAR(255)`, null=True, blank=True
  - `needs_manual_review`: `BooleanField`, default=False, indexed (flags oversold orders requiring manual intervention)
  - `internal_note`: `TextField`, blank=True, default=`''` (audit reason for oversell/refund events)
  - `receipt_downloaded_at`: `DateTimeField`, null=True, blank=True
  - `created_at`, `updated_at`: Timestamps
- `OrderItem`:
  - `order`: FK to `Order` (CASCADE)
  - `product`: FK to `Product` (`SET_NULL`, null=True)
  - `product_name`: `VARCHAR(255)` snapshot
  - `unit_price`: `Decimal(10, 2)` snapshot
  - `quantity`: `PositiveIntegerField` with `CheckConstraint(quantity >= 1)`

### 3.5 ProcessedStripeEvent Table (`orders_processedstripeevent`)
- `event_id`: `VARCHAR(255)`, primary_key/unique
- `event_type`: `VARCHAR(100)`
- `processed_at`: `DateTimeField(auto_now_add=True)`

---

## 4. API Endpoints Contract
- **Health:**
  - `GET /api/health/` -> `{ status: "ok", database: "connected" }`
- **Auth:**
  - `POST /api/auth/register/` -> `{ username, email, password, password_confirm }`
  - `POST /api/auth/login/` -> `{ username, password }` => `{ access, refresh, user }`
  - `POST /api/auth/token/refresh/` -> `{ refresh }` => `{ access, refresh }`
  - `POST /api/auth/logout/` -> `{ refresh }` => blacklist token
  - `GET /api/auth/me/` -> Current user profile
- **Catalog:**
  - `GET /api/categories/` -> List categories (cached via `CATEGORY_LIST_CACHE_KEY`)
  - `GET /api/products/` -> Filterable/searchable/sortable paginated product list (`PAGE_SIZE = 12`)
  - `GET /api/products/<slug>/` -> Detail by slug
- **Cart:**
  - `GET /api/cart/` -> Fetch user cart items, total amount, item count
  - `POST /api/cart/items/` -> `{ product_id, quantity }`
  - `PATCH /api/cart/items/<id>/` -> `{ quantity }`
  - `DELETE /api/cart/items/<id>/` -> Remove item
  - `POST /api/cart/clear/` -> Empty cart
- **Orders & Checkout:**
  - `POST /api/orders/checkout/` -> Initiates `Pending` order & returns Stripe session URL
  - `POST /api/orders/webhook/stripe/` -> Verifies & processes Stripe webhook events
  - `POST /api/orders/verify-session/` -> Verifies checkout session status (`200` on Paid/Pending, `409` on oversell Refund)
  - `POST /api/orders/<uuid:pk>/cancel/` -> Cancels a `Pending` order
  - `POST /api/orders/<uuid:pk>/record-slip-download/` -> Records `receipt_downloaded_at` on `Paid` orders
  - `GET /api/orders/` -> Customer order list
  - `GET /api/orders/<uuid:pk>/` -> Customer order detail

---

## 5. Security & Error Handling Standards
- Strict `SECRET_KEY` enforcement (`ImproperlyConfigured` if missing/empty) and `DEBUG=False` by default.
- Token rotation and blacklisting via DRF SimpleJWT Blacklist.
- Rate limits: `5/minute` on `auth`, `30/minute` on `checkout`, `120/minute` (`anon`), and `300/minute` (`user`).
- Consistent JSON error responses: `{"detail": "..."}` or field-level validation errors.
