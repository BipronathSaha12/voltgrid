# VoltGrid - Product Requirements Document (PRD)

## 1. Executive Summary & Vision
**VoltGrid** is a production-grade, single-vendor electronics and gadgets e-commerce platform designed for discerning tech enthusiasts, professional creators, and everyday consumers. VoltGrid pairs an institutional, high-trust storefront with a secure, highly resilient backend engineered for financial accuracy and transactional integrity.

The core brand ethos is rooted in clarity, minimalism, precision engineering, and zero visual gimmicks. The platform features curated hardware across five core categories:
1. **Smartwatches & Wearables**
2. **Headsets & Audio**
3. **Keyboards & Input**
4. **Power & Charging**
5. **Accessories**

---

## 2. Target Personas
- **The Modern Professional:** Demands dependable daily-carry technology, clear specifications, and transparent inventory counts.
- **The Audio & Desk Enthusiast:** Values clean aesthetics, accurate product representations, and swift, frictionless checkout.
- **The Store Administrator / Vendor:** Manages catalog items, monitors real-time inventory levels, inspects payment lifecycles, and audits completed orders via a dedicated administrative back-office.

---

## 3. Core Functional Requirements

### 3.1 Catalog & Product Discovery
- **Structured Categories:** 5 well-defined hardware categories.
- **Rich Product Attributes:** Title, slug, description, formatted currency pricing (USD), live stock count, high-resolution product imagery, and active status flag.
- **Inventory Visibility:** Products display dynamic stock status. Out-of-stock items (`stock = 0`) feature high-contrast warning badges, and the UI disables the "Add to Cart" and purchase actions.
- **Search, Filter & Sort:** Instant client-side search by title/description, category filtering tabs, and sorting by price (asc/desc) and date added.

### 3.2 Persistent Shopping Cart
- **User Scoping:** Authenticated users maintain a persistent server-side cart synchronized across sessions.
- **Inventory Capping:** Cart item quantities cannot exceed the live in-stock inventory of the target product.
- **Dynamic Calculation:** Item subtotals and overall cart totals are recalculated automatically.

### 3.3 Seamless Checkout & Payment Processing
- **Shipping Validation:** Mandatory delivery details (Full Name, Address, City, Postal Code, Phone Number).
- **Server-Side Pricing Guarantee:** Client-supplied prices are strictly rejected; the backend computes line amounts and total sums directly from PostgreSQL snapshots.
- **Stripe Hosted Checkout:** Offloads sensitive card processing to Stripe Checkout in Test/Sandbox mode. Supports the standard test card `4242 4242 4242 4242`.
- **Atomic Stock Reservation & Fulfillment:** Stock is reserved or decremented upon successful payment confirmation (via Stripe Webhook or authenticated session verification) within an atomic database transaction.

### 3.4 Order Tracking & Customer History
- **Itemized History:** Customers can review prior orders with exact product snapshots (name, unit price, quantity) captured at the time of purchase.
- **Lifecycle Statuses:** Clear visual status tags: `Pending`, `Paid`, `Failed`.

### 3.5 Vendor Back-Office (Admin)
- Powered by Django Admin (`/admin/`), restricted exclusively to superuser and staff credentials.
- Image previews for products, real-time stock indicators with warning highlights for low/zero stock, and comprehensive order detail views with inline line-item lists and read-only Stripe IDs.

---

## 4. Non-Functional Requirements
- **Security:** Zero plaintext credentials, token blacklisting upon logout, CSRF & CORS restrictions, DRF scoped rate throttling, and cryptographic Stripe webhook validation.
- **Performance:** Sub-second API response times, paginated product queries, responsive Tailwind CSS layouts, and optimized image delivery.
- **Reliability:** Idempotent webhook handling with zero duplicate stock deductions or duplicate order states.
