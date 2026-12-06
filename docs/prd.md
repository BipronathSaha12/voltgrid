# VoltGrid - Product Requirements Document (PRD)

## 1. Executive Summary & Vision
**VoltGrid** is a single-vendor electronics and hardware e-commerce platform designed for tech enthusiasts, creators, and everyday consumers. VoltGrid pairs an institutional storefront with a hardened Django REST Framework backend engineered for server-side pricing accuracy and transactional integrity.

The platform features curated hardware across five core categories:
1. **Smartwatches & Wearables**
2. **Headsets & Audio**
3. **Keyboards & Input**
4. **Power & Charging**
5. **Accessories**

---

## 2. Target Personas
- **The Modern Professional:** Demands dependable daily-carry technology, clear specifications, and transparent inventory counts.
- **The Audio & Desk Enthusiast:** Values clean aesthetics, accurate product representations, and frictionless checkout.
- **The Store Administrator / Vendor:** Manages catalog items, monitors real-time inventory levels, audits oversell/refund flags, and inspects completed orders via Django Admin.

---

## 3. Core Functional Requirements

### 3.1 Catalog & Product Discovery
- **Structured Categories:** 5 core hardware categories (`Smartwatches & Wearables`, `Headsets & Audio`, `Keyboards & Input`, `Power & Charging`, `Accessories`).
- **Rich Product Attributes:** Title, slug, description, formatted USD pricing, live stock count, product imagery (with local Pillow placeholder generation during seeding), and active visibility flag.
- **Inventory Visibility:** Products display dynamic stock status. Out-of-stock items (`stock = 0`) feature clear warning badges, and the UI disables "Add to Cart" and purchase actions.
- **Search, Filter & Sort:** Server-side search across name/description/category, category filtering, in-stock filtering, price range filtering, sorting (`Newest Arrivals`, `Price: Low to High`, `Price: High to Low`, `Alphabetical`), and paginated browsing (`PAGE_SIZE = 12`).

### 3.2 Persistent Shopping Cart
- **User Scoping:** Authenticated users maintain a persistent server-side cart synchronized across sessions.
- **Inventory Capping:** Cart item quantities cannot exceed the live in-stock inventory of the target product.
- **Dynamic Calculation:** Item subtotals and overall cart totals are computed from authoritative database prices.

### 3.3 Checkout, Payment Processing & Oversell Protection
- **Shipping Validation:** Mandatory delivery details (Full Name, Address, City, Postal Code, Phone Number).
- **Server-Side Pricing Guarantee:** Client-supplied prices are ignored; the backend computes line amounts and totals directly from database product records.
- **Stripe Hosted Checkout:** Offloads card processing to Stripe Checkout (`allowed_payment_method_types=['card']`) outside database row locks.
- **Atomic Stock Fulfillment & Oversell Refunds:** Upon verified payment confirmation (Stripe webhook or `/api/orders/verify-session/`), all product rows are locked via `select_for_update()` inside `transaction.atomic()`. Stock is verified for **all** line items before any deduction. If an item is oversold at payment time, stock and cart remain untouched and an automatic idempotent Stripe refund is issued (`Refunded`), or flagged for manual review (`Oversold Needs Refund`) if the Stripe API call fails.

### 3.4 Order Tracking, Lifecycle & Extended Storefront Features
- **Itemized History:** Customers can review prior orders with immutable line-item snapshots (`product_name`, `unit_price`, `quantity`) captured at checkout.
- **Lifecycle Statuses:** `Pending`, `Paid`, `Failed`, `Expired`, `Refunded`, and `Oversold Needs Refund`.
- **Extended Features:** Printable and downloadable self-contained HTML Payment Slips with backend download tracking (`receipt_downloaded_at`), plus Cart History displayed on `/cart`.

### 3.5 Vendor Back-Office (Admin)
- Powered by Django Admin (`/admin/`), restricted to staff and superuser accounts.
- Product thumbnail previews, stock level filters/badges, bulk restock/activation actions, `needs_manual_review` and `internal_note` oversell audit visibility, deduplicated `ProcessedStripeEvent` logs, and streaming CSV order export.

---

## 4. Non-Functional Requirements
- **Security:** `SECRET_KEY` required strictly from environment (`ImproperlyConfigured` if missing/empty), `DEBUG` defaults to `False`, SimpleJWT refresh rotation & blacklisting, CORS restrictions, DRF scoped rate throttling, and cryptographic Stripe webhook signature verification.
- **Zero-Dependency Local Setup & Testing:** Runs locally out-of-the-box with SQLite + `LocMemCache` (with optional PostgreSQL `pg_trgm` GIN indexes and Redis in production), and executes the full test suite on `:memory:` SQLite with mocked Stripe calls.
- **Reliability:** Idempotent webhook processing (`ProcessedStripeEvent`) and atomic fulfillment with zero duplicate stock deductions.
