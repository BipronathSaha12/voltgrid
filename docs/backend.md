# VoltGrid - Backend Architecture & Implementation Guide

## 1. Modular Architecture
The Django project is organized under `backend/` using an idiomatic modular structure:
- **`voltgrid/`**: Project root configuration (`settings.py`, `urls.py`, `wsgi.py`, `asgi.py`).
- **`accounts/`**: Authentication, custom user profiles (if needed), registration, JWT viewsets, rate throttling, and permissions.
- **`catalog/`**: Category and Product models, serializers, read-only viewsets, search/filtering with `django-filter`, and image validators.
- **`cart/`**: Cart and CartItem models, stock validation logic, cart serializers, and authenticated cart endpoints.
- **`orders/`**: Order, OrderItem, and ProcessedStripeEvent models, Stripe checkout session creator, atomic fulfillment service, webhook handler, and customer order history views.
- **`scripts/`**: Image fetcher and CLI automation tools.
- **`management/commands/`**: Custom management commands (`seed_store`).

---

## 2. Django Settings Configuration & Security Hardening
- **Environment Driven:** Uses `environ.Env` with sane defaults. Reads `backend/.env`.
- **Database Engine:** `django.db.backends.postgresql` with options configured for performance.
- **CORS Setup:** `corsheaders.middleware.CorsMiddleware` configured to permit frontend origin (`http://localhost:5173`, `http://127.0.0.1:5173`).
- **Authentication:**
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
- **JWT Lifespan & Blacklist:**
  - Access Token: 15 minutes
  - Refresh Token: 7 days, with `ROTATE_REFRESH_TOKENS=True` and `BLACKLIST_AFTER_ROTATION=True`.

---

## 3. Data Models & Relationships

### 3.1 Catalog Models
```python
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', validators=[validate_image_file])
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

### 3.2 Cart Models
```python
class Cart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    
    class Meta:
        unique_together = ('cart', 'product')
```

### 3.3 Order Models
```python
class Order(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_PAID = 'Paid'
    STATUS_FAILED = 'Failed'
    PAYMENT_STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PAID, 'Paid'),
        (STATUS_FAILED, 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    full_name = models.CharField(max_length=255)
    address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    phone = models.CharField(max_length=30)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default=STATUS_PENDING)
    stripe_checkout_session_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    stripe_payment_intent_id = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

---

## 4. Django Admin Customization
- **ProductAdmin:**
  - Thumbnails rendered via `mark_safe` for image previews.
  - Stock indicator badges (Green for in stock, Red/Bold for out of stock, Yellow for low stock <= 5).
  - Search fields: `name`, `slug`, `category__name`.
  - Filters: `category`, `is_active`, `stock`.
- **OrderAdmin:**
  - Inline display of `OrderItemInline` (read-only snapshots).
  - Read-only fields: `id`, `total_amount`, `stripe_checkout_session_id`, `stripe_payment_intent_id`, `created_at`, `updated_at`.
  - Color-coded payment status column.
  - Search: `id`, `user__username`, `full_name`, `stripe_checkout_session_id`.
