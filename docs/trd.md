# VoltGrid - Technical Requirements Document (TRD)

## 1. System Architecture Overview
VoltGrid implements a decoupled, API-first architecture featuring a high-performance React (Vite) single-page application (SPA) communicating over REST with a robust Python/Django backend backed by PostgreSQL.

```
+-------------------------------------------------------------+
|                     Client Browser                          |
|  React 18 + Vite + Tailwind CSS + React Router v6 + Axios   |
+-------------------------------------------------------------+
                              |
                              | HTTPS / JSON (JWT Auth)
                              v
+-------------------------------------------------------------+
|                     Django REST Backend                     |
|  - django-cors-headers & django-environ                     |
|  - djangorestframework-simplejwt (Token Blacklist)          |
|  - Modular Apps: accounts, catalog, cart, orders            |
|  - Scoped Throttling & Django Password Validators           |
+-------------------------------------------------------------+
            |                                    |
            | ORM (psycopg2/psycopg)             | HTTPS / Webhooks
            v                                    v
+--------------------------+          +-----------------------+
|  PostgreSQL Database     |          | Stripe API / Checkout |
|  - Strict Foreign Keys   |          | - Test Mode SDK       |
|  - Decimal Precision     |          | - Webhook Signatures  |
|  - Select For Update     |          +-----------------------+
+--------------------------+
```

---

## 2. Technology Stack & Runtime Specifications

### 2.1 Backend Runtime
- **Language:** Python 3.10+
- **Web Framework:** Django 5.x / Django REST Framework (DRF) 3.15+
- **Authentication:** `djangorestframework-simplejwt` with `rest_framework_simplejwt.token_blacklist`
- **Database Driver:** `psycopg2-binary` or `psycopg[binary]`
- **CORS Management:** `django-cors-headers`
- **Configuration:** `django-environ` reading `.env`
- **Image Processing:** `Pillow`
- **Payment Processing:** Official `stripe` Python SDK

### 2.2 Frontend Runtime
- **Build Tool:** Vite 5.x / 6.x
- **Framework:** React 18+
- **Routing:** React Router v6
- **Styling:** Tailwind CSS (utility-first, slate palette)
- **HTTP Client:** Axios with dynamic request/response interceptors and silent token refresh
- **Icons:** `lucide-react`

### 2.3 Persistence Tier
- **Database Engine:** PostgreSQL 15+ / 16+
- **Transaction Isolation:** Read Committed with explicit `transaction.atomic()` and `select_for_update()` for financial and inventory modifications.

---

## 3. Database Schema Specifications

### 3.1 Category Table (`catalog_category`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | BigAutoField | Primary Key | Identifier |
| `name` | VARCHAR(100) | Unique, NOT NULL | Category name |
| `slug` | SlugField(120) | Unique, Index, NOT NULL | URL-safe slug |
| `description` | TEXT | Blank, Nullable | Detailed category description |
| `created_at` | DateTimeField | auto_now_add=True | Creation timestamp |

### 3.2 Product Table (`catalog_product`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | BigAutoField | Primary Key | Identifier |
| `category_id` | BigInteger | FK(Category) on_delete=PROTECT | Parent category |
| `name` | VARCHAR(255) | NOT NULL | Product title |
| `slug` | SlugField(255) | Unique, Index, NOT NULL | URL-safe slug |
| `description` | TEXT | NOT NULL | Specifications & overview |
| `price` | Decimal(10,2) | CheckConstraint(price >= 0.01) | Unit retail price in USD |
| `stock` | PositiveIntegerField | Default=0, NOT NULL | Available inventory units |
| `image` | ImageField | upload_to="products/", NOT NULL | Product image |
| `is_active` | BooleanField | Default=True, NOT NULL | Catalog visibility flag |
| `created_at` | DateTimeField | auto_now_add=True | Creation timestamp |
| `updated_at` | DateTimeField | auto_now=True | Last modified timestamp |

### 3.3 Cart & CartItem Tables (`cart_cart`, `cart_cartitem`)
- `Cart`: 1-to-1 relationship with `User`. Tracks `created_at` and `updated_at`.
- `CartItem`: Foreign keys to `Cart` (CASCADE) and `Product` (CASCADE). PositiveIntegerField `quantity` (>= 1). Unique constraint on `['cart', 'product']`.

### 3.4 Order & OrderItem Tables (`orders_order`, `orders_orderitem`)
- `Order`:
  - `id`: UUID Primary Key (`uuid.uuid4`)
  - `user`: Foreign Key to `User` (on_delete=CASCADE or SET_NULL)
  - `full_name`, `address`, `city`, `postal_code`, `phone`: Shipping fields
  - `total_amount`: Decimal(10, 2)
  - `payment_status`: ChoiceField (`Pending`, `Paid`, `Failed`), default=`Pending`
  - `stripe_checkout_session_id`: VARCHAR(255), unique, null=True, blank=True
  - `stripe_payment_intent_id`: VARCHAR(255), null=True, blank=True
  - `created_at`, `updated_at`: Timestamps
- `OrderItem`:
  - `order`: FK to `Order` (CASCADE)
  - `product`: FK to `Product` (SET_NULL, null=True)
  - `product_name`: VARCHAR(255) snapshot
  - `unit_price`: Decimal(10, 2) snapshot
  - `quantity`: PositiveIntegerField

### 3.5 ProcessedStripeEvent Table (`orders_processedstripeevent`)
- `event_id`: VARCHAR(255), primary_key/unique
- `event_type`: VARCHAR(100)
- `processed_at`: DateTimeField(auto_now_add=True)

---

## 4. API Endpoints Contract
- **Auth:**
  - `POST /api/auth/register/` -> `{ username, email, password }`
  - `POST /api/auth/login/` -> `{ username, password }` => `{ access, refresh, user }`
  - `POST /api/auth/token/refresh/` -> `{ refresh }` => `{ access }`
  - `POST /api/auth/logout/` -> `{ refresh }` => blacklist token
  - `GET /api/auth/me/` -> Current user profile
- **Catalog:**
  - `GET /api/categories/` -> List categories
  - `GET /api/products/` -> Filterable/searchable product list with pagination
  - `GET /api/products/<slug>/` -> Detail by slug
- **Cart:**
  - `GET /api/cart/` -> Fetch user cart items, total amount, item count
  - `POST /api/cart/items/` -> `{ product_id, quantity }`
  - `PATCH /api/cart/items/<id>/` -> `{ quantity }`
  - `DELETE /api/cart/items/<id>/` -> Remove item
  - `POST /api/cart/clear/` -> Empty cart
- **Orders & Checkout:**
  - `POST /api/orders/checkout/` -> Initiates order & returns Stripe session URL
  - `POST /api/orders/webhook/stripe/` -> Listens for Stripe webhook events
  - `POST /api/orders/verify-session/` -> Verifies checkout session status upon return
  - `POST /api/orders/<uuid:id>/cancel/` -> Cancels a pending order
  - `GET /api/orders/` -> Customer order list
  - `GET /api/orders/<uuid:id>/` -> Customer order detail

---

## 5. Security & Error Handling Standards
- Strict token revocation via DRF SimpleJWT Blacklist.
- Rate limits: 5/min on login/register endpoints, 60/min on checkout endpoints, 120/min on general endpoints.
- Consistent standard JSON error responses: `{"detail": "..."}` or `{"errors": {...}}`.
