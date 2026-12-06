# VoltGrid - Frontend Architecture & Design System

## 1. Design System & Aesthetic Principles
VoltGrid's visual language is engineered for a high-trust consumer hardware storefront using Tailwind CSS:
- **Canvas:** Neutral slate background (`#F8FAFC`, `bg-slate-50`).
- **Surfaces:** White cards and panels (`#FFFFFF`, `bg-white`) with 1px dividers (`#E2E8F0`, `border-slate-200`).
- **Typography:** Slate color hierarchy (`text-slate-900` headings, `text-slate-600` body/metadata).
- **Accents:**
  - Primary actions: Deep Slate (`bg-slate-900` hover `bg-slate-800`).
  - Active/Paid/In-Stock accents: Teal (`bg-teal-50`, `text-teal-700`/`text-teal-800`).
  - Refunded (Oversell): Indigo (`bg-indigo-50`, `text-indigo-800`).
  - Expired: Neutral Slate (`bg-slate-100`, `text-slate-700`).
  - Out-of-Stock / Failed / Refund Pending Review: Crimson (`bg-red-50`, `text-red-700`/`text-red-800`).

---

## 2. Directory Structure (`frontend/`)
```text
frontend/
├── public/
│   └── assets/
│       ├── favicon.svg
│       └── products/            # Static product image fallbacks
├── src/
│   ├── components/
│   │   ├── common/
│   │   │   └── Skeleton.jsx     # Loading skeleton cards
│   │   ├── layout/
│   │   │   ├── Navbar.jsx
│   │   │   ├── Footer.jsx
│   │   │   └── ProtectedRoute.jsx
│   │   └── product/
│   │       ├── ProductCard.jsx
│   │       └── StockBadge.jsx
│   ├── context/
│   │   ├── AuthContext.jsx      # Token storage, login, register, logout, current user
│   │   └── CartContext.jsx      # Cart items, live stock capping, backend sync
│   ├── pages/
│   │   ├── HomePage.jsx             # Filterable/searchable/paginated catalog
│   │   ├── ProductDetailPage.jsx    # Specs, image, quantity selector, add to cart
│   │   ├── CartPage.jsx             # Active cart + Cart History & Payment Slips
│   │   ├── CheckoutPage.jsx         # Shipping form & Stripe Checkout redirect
│   │   ├── PaymentSuccessPage.jsx   # Stripe session verification & receipt
│   │   ├── PaymentCancelPage.jsx    # Cancellation handling & cart retention
│   │   ├── OrderHistoryPage.jsx     # Paginated order ledger with status badges
│   │   ├── OrderDetailPage.jsx      # Invoice snapshot & printable/downloadable slip
│   │   ├── LoginPage.jsx            # Authentication form
│   │   └── RegisterPage.jsx         # Registration form
│   ├── services/
│   │   ├── api.js               # Axios instance with silent JWT refresh interceptor
│   │   ├── auth.service.js      # Auth API wrappers
│   │   ├── catalog.service.js   # Categories & products API
│   │   ├── cart.service.js      # Cart CRUD API
│   │   └── order.service.js     # Checkout, verification, orders & slip API
│   ├── utils/
│   │   ├── paymentSlip.js       # Self-contained HTML slip generator, print iframe & download tracker
│   │   └── url.js               # API origin, media URL & Django Admin URL helpers
│   ├── App.jsx                  # Router configuration & context providers
│   ├── index.css                # Tailwind directives & base styles
│   └── main.jsx                 # React DOM entry point
├── .env.example
├── package.json
├── tailwind.config.js
├── vercel.json
└── vite.config.js
```

---

## 3. Axios Interceptor & Silent JWT Refresh
The API client (`src/services/api.js`) manages authentication automatically:
1. **Request Interceptor:** Injects `Authorization: Bearer <access_token>` from `localStorage` into outgoing requests.
2. **Response Interceptor:**
   - Detects `401 Unauthorized` responses.
   - Posts the stored `refresh_token` to `/api/auth/token/refresh/`.
   - On success, updates `localStorage`, updates the failed request header, and replays the original request.
   - On failure, clears local auth state and redirects to `/login`.

---

## 4. Key Page Interactions

### 4.1 Home Page (`/`)
- Category pill selector (`All`, `Smartwatches & Wearables`, `Headsets & Audio`, `Keyboards & Input`, `Power & Charging`, `Accessories`).
- Debounced server-side search, in-stock filter, sort selector, and windowed numeric pagination with direct page jumping.
- `ProductCard` grid with `StockBadge` pills and image fallback to `/assets/products/<slug>.jpg`.

### 4.2 Product Detail Page (`/products/:slug`)
- Two-column layout: product imagery on the left; category, title, price, live stock badge, description, quantity picker (bounded by available stock), and **Add to Cart** action on the right.
- When `stock === 0`, **Add to Cart** is disabled.

### 4.3 Cart Page (`/cart`)
- **Active Cart:** Quantity controls (capped at live stock), line subtotals, clear cart, and sticky order summary linking to `/checkout`.
- **Cart History & Payment Slips:** Renders past orders with status badges (`Payment Completed`, `Refunded (Oversell)`, `Refund Pending Review`, `Session Expired`, `Cancelled / Failed`, `Pending Payment`), printable slip iframe, and downloadable HTML receipts.

### 4.4 Checkout & Payment Return (`/checkout`, `/payment/success`, `/payment/cancel`)
- `/checkout` collects shipping details and posts to `POST /api/orders/checkout/` to redirect to Stripe Hosted Checkout.
- `/payment/success?session_id=...` calls `POST /api/orders/verify-session/` and refreshes the cart. If the backend returns `409 Conflict` because an item went out of stock during payment and triggered a refund, the error state displays the refund status and links to `/orders`.
- `/payment/cancel?order_id=...` notifies `POST /api/orders/<uuid:pk>/cancel/` while leaving cart items intact.
