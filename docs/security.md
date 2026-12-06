# VoltGrid - Security Architecture & Threat Model

## 1. Security Overview & Defense-in-Depth
VoltGrid incorporates defensive controls across configuration, authentication, authorization, database concurrency, and Stripe payment verification.

---

## 2. Threat Modeling & Safeguards

### 2.1 Broken Object Level Authorization (BOLA) & IDOR
- **Risk:** User A attempts to read or modify User B's cart, orders, or payment slips.
- **Safeguard:**
  - `Cart` endpoints derive ownership strictly from `request.user`.
  - `Order` endpoints use UUIDv4 identifiers and filter unconditionally by `user=self.request.user`.
  - Unauthenticated requests to private endpoints return `401 Unauthorized`; cross-user lookups return `404 Not Found`.

### 2.2 Client-Side Price Tampering
- **Risk:** A client submits manipulated product prices or totals during checkout.
- **Safeguard:**
  - `CheckoutRequestSerializer` accepts only shipping fields (`full_name`, `address`, `city`, `postal_code`, `phone`).
  - Line prices and `total_amount` are calculated server-side from database `Product` rows, and verified again against Stripe's `amount_total` and `currency` inside `fulfill_paid_order()`.

### 2.3 Race Conditions, Stock Underflow & Overselling
- **Risk:** Concurrent buyers purchase the last units of a product between checkout session creation and payment settlement.
- **Safeguard:**
  - `CheckoutView` validates stock in memory before calling Stripe, then re-validates under `Product.objects.select_for_update()` inside `transaction.atomic()` (expiring the Stripe session and returning `400` if stock dropped mid-flight).
  - `fulfill_paid_order()` locks all order items' products via `select_for_update()` and verifies `product.stock >= item.quantity` for **all** items before deducting any stock.
  - If an item is oversold at settlement time, stock is never clamped or decremented and the cart is not cleared; an idempotent full Stripe refund is triggered (`Refunded`), or flagged for manual review (`Oversold Needs Refund`, `needs_manual_review=True`) if the Stripe API call fails.

### 2.4 Cryptographic Token Handling & Revocation
- **JWT Lifetimes:** 15-minute access tokens and 7-day rotating refresh tokens (`ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True`).
- **Blacklisting:** Logging out via `/api/auth/logout/` blacklists the user's refresh token (rejecting cross-user token revocation attempts with `403 Forbidden`).
- **Password Hashing & Validation:** Django PBKDF2-SHA256 with `UserAttributeSimilarityValidator`, `MinimumLengthValidator(8)`, `CommonPasswordValidator`, and `NumericPasswordValidator`.

### 2.5 Scoped Rate Limiting (Anti-Abuse)
- `auth` scope (`/api/auth/login/`, `/api/auth/register/`): `5/minute`.
- `checkout` scope (`/api/orders/checkout/`): `30/minute`.
- General API reads/writes: `120/minute` (`anon`), `300/minute` (`user`).

### 2.6 Transport, Headers & CORS Hardening
- `django-cors-headers` restricts cross-origin access to configured `CORS_ALLOWED_ORIGINS` (and optional regexes).
- Parameterized queries via Django ORM prevent SQL injection; `format_html` escapes admin HTML snippets.
- Configured security headers: `SECURE_CONTENT_TYPE_NOSNIFF=True`, `X_FRAME_OPTIONS='DENY'`, `REFERRER_POLICY='same-origin'`, `SESSION_COOKIE_HTTPONLY=True`, `CSRF_COOKIE_HTTPONLY=True`, plus production HTTPS proxy headers, `SECURE_SSL_REDIRECT`, secure cookies, and HSTS (`31536000` seconds) when `DEBUG=False` and enabled.

---

## 3. Secret Management & Zero-Leak Policy
- `voltgrid/settings.py` has **no** hardcoded `SECRET_KEY` fallback; missing or empty `SECRET_KEY` raises `ImproperlyConfigured`.
- `DEBUG` defaults to `False`.
- `voltgrid/test_settings.py` isolates an explicit test-only key for automated tests.
- `backend/.env.example` and `frontend/.env.example` contain safe non-functional placeholders only.
- `.gitignore` excludes `.env`, `.env.*`, `*.sqlite3`, and `media/` / `backend/media/` binary assets.
