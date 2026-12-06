# VoltGrid - Backend Architecture & Implementation Guide

## 1. Modular Architecture
The Django project is organized under `backend/` using a modular structure:
- **`voltgrid/`**: Root configuration (`settings.py`, `test_settings.py`, `urls.py`, `wsgi.py`, `asgi.py`, `bootstrap.py`).
- **`accounts/`**: Registration, case-insensitive username/email login, functional `UPPER(...)` user indexes, JWT rotation/blacklisting, and scoped throttling.
- **`catalog/`**: `Category` and `Product` models, read-only viewsets, `django-filter` filtering, `LocMemCache`/`RedisCache` category caching, PostgreSQL-conditional `pg_trgm` GIN indexes, and management commands (`seed_store`, `seed_products`).
- **`cart/`**: `Cart` and `CartItem` models, live stock capping, `Prefetch`-optimized serialization (`<= 3` SQL queries), and authenticated cart endpoints.
- **`orders/`**: `Order`, `OrderItem`, and `ProcessedStripeEvent` models, non-blocking Stripe checkout session creation, atomic `fulfill_paid_order()` service with oversell refunds, webhook handler, customer order views, and `prune_stale_records` management command.
- **`scripts/`**: Optional real-image fetcher (`fetch_gadget_images.py`) and local Stripe CLI webhook helper (`start_stripe_webhook.ps1`).

---

## 2. Django Settings Configuration & Security Hardening
- **Strict Environment Config (`voltgrid/settings.py`):**
  - Reads `backend/.env` (or `VOLTGRID_ENV_FILE` when specified) via `django-environ`.
  - `SECRET_KEY` is read strictly from `os.getenv("SECRET_KEY", "").strip()`; raises `django.core.exceptions.ImproperlyConfigured` if missing or empty.
  - `DEBUG` defaults to `False`: `DEBUG = os.getenv("DEBUG", "False").lower() == "true"`.
- **Database Engine:**
  - Defaults to `django.db.backends.sqlite3` (`db.sqlite3`) when `DATABASE_URL` and PostgreSQL `DB_*` hints are absent.
  - Supports PostgreSQL / Neon automatically when `DATABASE_URL` or `DB_ENGINE=django.db.backends.postgresql` is set.
- **Caching:**
  - Uses `django.core.cache.backends.redis.RedisCache` only when `REDIS_URL` is provided; falls back cleanly to `django.core.cache.backends.locmem.LocMemCache` by default.
- **Test Configuration (`voltgrid/test_settings.py`):**
  - Automatically selected by `manage.py` when `test` is in `sys.argv`.
  - Provides an explicit test-only `SECRET_KEY`, in-memory SQLite (`:memory:`), `LocMemCache`, and disables DRF throttling.
- **REST Framework & JWT:**
  ```python
  REST_FRAMEWORK = {
      'DEFAULT_AUTHENTICATION_CLASSES': (
          'rest_framework_simplejwt.authentication.JWTAuthentication',
      ),
      'DEFAULT_PERMISSION_CLASSES': (
          'rest_framework.permissions.IsAuthenticatedOrReadOnly',
      ),
      'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
      'PAGE_SIZE': 12,
      'DEFAULT_THROTTLE_CLASSES': [
          'rest_framework.throttling.AnonRateThrottle',
          'rest_framework.throttling.UserRateThrottle',
          'rest_framework.throttling.ScopedRateThrottle',
      ],
      'DEFAULT_THROTTLE_RATES': {
          'anon': '120/minute',
          'user': '300/minute',
          'auth': '5/minute',
          'checkout': '30/minute',
      }
  }
  ```
  - Access Token: 15 minutes; Refresh Token: 7 days (`ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True`).

---

## 3. Data Models & Relationships

### 3.1 Catalog Models
- `Category`: `name` (unique), `slug` (unique, indexed), `description`, `created_at`. Invalidates `CATEGORY_LIST_CACHE_KEY` on `post_save`/`post_delete`.
- `Product`: `category` (`PROTECT`), `name`, `slug` (unique, indexed), `description`, `price` (`Decimal(10,2)`, `MinValueValidator(0.01)` + DB `CheckConstraint`), `stock` (`PositiveIntegerField`), `image` (`validate_image_file` <= 2MB, `.jpg`/`.jpeg`/`.png`/`.webp`), `is_active`, timestamps.

### 3.2 Cart Models
- `Cart`: `OneToOneField` to `User`.
- `CartItem`: `ForeignKey` to `Cart` and `Product`, `quantity` (`CheckConstraint(quantity >= 1)`), `unique_together = ('cart', 'product')`.

### 3.3 Order Models (`orders/models.py`)
```python
class Order(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_PAID = 'Paid'
    STATUS_FAILED = 'Failed'
    STATUS_EXPIRED = 'Expired'
    STATUS_REFUNDED = 'Refunded'
    STATUS_OVERSOLD_NEEDS_REFUND = 'Oversold Needs Refund'

    PAYMENT_STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PAID, 'Paid'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_EXPIRED, 'Expired'),
        (STATUS_REFUNDED, 'Refunded'),
        (STATUS_OVERSOLD_NEEDS_REFUND, 'Oversold - Needs Refund'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    full_name = models.CharField(max_length=255)
    address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    phone = models.CharField(max_length=30)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=32, choices=PAYMENT_STATUS_CHOICES, default=STATUS_PENDING)
    stripe_checkout_session_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    stripe_payment_intent_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_refund_id = models.CharField(max_length=255, null=True, blank=True)
    needs_manual_review = models.BooleanField(default=False, db_index=True)
    internal_note = models.TextField(blank=True, default='')
    receipt_downloaded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

---

## 4. Management Commands
- **`python manage.py seed_products` (or `seed_store`):** Seeds 5 categories, 20 realistic products by default (configurable via `--count N`, e.g., `--count 5050`), generates lightweight Pillow JPEG placeholders locally in `MEDIA_ROOT/products/` when missing, and creates `admin` / `customer` test users idempotently.
- **`python manage.py prune_stale_records`:** Fallback scheduled maintenance command that expires stale `Pending` orders (`--pending-hours 24`), prunes old `ProcessedStripeEvent` rows (`--webhook-days 90`), and flushes expired JWT blacklist entries (supports `--dry-run`).

---

## 5. Django Admin Customization
- **`ProductAdmin`:**
  - Thumbnails rendered safely via `django.utils.html.format_html`.
  - Stock indicator badges (`IN STOCK`, `LOW STOCK`, `OUT OF STOCK`), `StockLevelFilter`, inline list editing (`price`, `stock`, `is_active`), and bulk actions (`restock_add_20`, `mark_out_of_stock`, `activate_products`, `deactivate_products`).
- **`OrderAdmin`:**
  - Inline read-only `OrderItemInline` snapshots.
  - `needs_manual_review` column and filter, `Oversell & Refund Audit` fieldset (`needs_manual_review`, `internal_note`, `stripe_refund_id`), `SlipDownloadedFilter`, and color-coded status badges (`PAID`, `REFUNDED (OVERSELL)`, `OVERSOLD - NEEDS REFUND`, `EXPIRED`, `FAILED`, `PENDING`).
  - Streaming CSV export action (`export_orders_csv`) using `StreamingHttpResponse`.
- **`ProcessedStripeEventAdmin`:**
  - Read-only webhook audit table with `show_full_result_count = False` and `date_hierarchy = 'processed_at'`.
