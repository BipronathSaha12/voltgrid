# VoltGrid - Frontend Architecture & Design System

## 1. Design System & Aesthetic Principles
VoltGrid's visual language is engineered for an institutional, high-trust consumer hardware brand. It rejects flashy gradients, whimsical cartoon illustrations, and chaotic layouts in favor of:
- **Canvas:** Neutral, crisp slate background (`#F8FAFC`, `bg-slate-50`).
- **Surfaces:** Clean white cards and panels (`#FFFFFF`, `bg-white`) bordered by subtle 1px dividers (`#E2E8F0`, `border-slate-200`).
- **Typography:** Slate color hierarchy (`text-slate-900` for primary headings, `text-slate-600` for body copy, `text-slate-400` for secondary metadata).
- **Accents:** High-contrast buttons and badges:
  - Primary button: Deep Obsidian Slate (`#0F172A`, `bg-slate-900` hover `bg-slate-800`).
  - Active/In-Stock accent: Deep Emerald / Teal (`#0F766E` / `#059669`).
  - Out-of-Stock accent: Slate-500 badge with muted grayscale thumbnail treatment.
  - Alert/Error: Crimson (`#DC2626`, `text-red-600`, `bg-red-50`).

---

## 2. Directory Structure (`frontend/src/`)
```
frontend/
├── public/
│   └── assets/
│       └── products/        # Local fallback/pre-seeded high-res product images
├── src/
│   ├── assets/              # Logos, brand icons
│   ├── components/
│   │   ├── layout/          # Navbar, Footer, Container, PageHeader
│   │   ├── common/          # Button, Input, Modal, Badge, Skeleton, Toast
│   │   └── product/         # ProductCard, ProductGrid, StockBadge, QuantityPicker
│   ├── context/
│   │   ├── AuthContext.jsx  # Token storage, login, register, logout, current user
│   │   └── CartContext.jsx  # Cart items, sync, add/update/delete, optimistic updates
│   ├── hooks/               # useDebounce, useToast, etc.
│   ├── pages/
│   │   ├── HomePage.jsx             # Filterable/searchable product showcase
│   │   ├── ProductDetailPage.jsx    # Full specs, high-res viewer, cart actions
│   │   ├── CartPage.jsx             # Itemized cart, quantity adjuster, order summary
│   │   ├── CheckoutPage.jsx         # Shipping form, order breakdown, Stripe redirect
│   │   ├── PaymentSuccessPage.jsx   # Order verification & success receipt
│   │   ├── PaymentCancelPage.jsx    # Cancellation handling & cart restoration
│   │   ├── OrderHistoryPage.jsx     # Order listing with status badges
│   │   ├── OrderDetailPage.jsx      # Snapshot breakdown & invoice view
│   │   ├── LoginPage.jsx            # Centered secure login
│   │   └── RegisterPage.jsx         # Centered secure registration
│   ├── services/
│   │   ├── api.js           # Axios instance with JWT refresh interceptor
│   │   ├── auth.service.js  # Auth API wrappers
│   │   ├── catalog.service.js# Products/categories API
│   │   ├── cart.service.js  # Cart CRUD API
│   │   └── order.service.js # Checkout & orders API
│   ├── App.jsx              # Router configuration & context providers
│   ├── index.css            # Tailwind directives & base typography
│   └── main.jsx             # React DOM entry point
├── .env.example
├── package.json
├── tailwind.config.js
└── vite.config.js
```

---

## 3. Axios Interceptor & Silent JWT Refresh
The API client (`src/services/api.js`) handles authentication seamlessly:
1. **Request Interceptor:** Injects `Authorization: Bearer <access_token>` from `localStorage` into all outgoing requests.
2. **Response Interceptor:**
   - Detects `401 Unauthorized` responses.
   - Automatically attempts to post the stored `refresh_token` to `/api/auth/token/refresh/`.
   - On success, updates `localStorage`, updates the failed request header, and replays the original request.
   - On failure, clears local auth state, triggers `AuthContext.logout()`, and redirects to `/login`.

---

## 4. Key Page Interactions

### 4.1 Home Page (`/`)
- Category pill selector (All, Smartwatches & Wearables, Headsets & Audio, Keyboards & Input, Power & Charging, Accessories).
- Search bar with 300ms debounce.
- Sort dropdown (Featured, Price: Low to High, Price: High to Low, Newest).
- Grid of clean `ProductCard` components featuring stock status pills ("In Stock: X units" or "Out of Stock").
- Skeleton loading cards while fetching data.

### 4.2 Product Detail Page (`/products/:slug`)
- Two-column layout: High-resolution image canvas on the left; product metadata, price, category badge, stock status, description, quantity selector (bounded by `min(1, stock)` and `max(stock)`), and "Add to Cart" button on the right.
- If `stock === 0`, "Add to Cart" is permanently disabled and labeled "Out of Stock".

### 4.3 Checkout Page (`/checkout`)
- Displays itemized line items and calculated total.
- Form fields: Full Name, Delivery Address, City, Postal Code, Contact Phone.
- Submitting the form calls `POST /api/orders/checkout/`, receiving a Stripe Checkout URL, and redirects the browser.

### 4.4 Payment Success (`/payment/success?session_id=...`)
- Reads `session_id` query param.
- Calls `POST /api/orders/verify-session/` with `{ session_id }`.
- Backend verifies the session with Stripe, ensures the order is fulfilled/paid, and empties the user's cart.
- Renders an order confirmation badge, order UUID, and button to view order details.
