# VoltGrid - Payment Integration & Stripe Fulfillment Specification

## 1. Core Principles of Transactional Integrity
1. **Zero Trust for Client Pricing:** The client never sends a `price` or `total` to the server. Prices and line totals are computed exclusively from database product records.
2. **Non-Blocking Checkout I/O:** Stripe Checkout session creation (`stripe.checkout.Session.create`) executes **outside** `transaction.atomic()` so external network latency never holds database row locks. Mid-flight inventory is re-verified under `select_for_update()` immediately before persisting the `Pending` order (and the Stripe session is expired if stock dropped during the API call).
3. **All-or-Nothing Stock Verification & Oversell Refunds:** Stock deduction occurs inside `@transaction.atomic` with deterministic `select_for_update()` row locks. Stock is verified (`product.stock >= item.quantity` and `product.is_active`) for **all** order items before any stock is deducted. If any item is oversold, no stock is deducted, the cart is kept intact, and an automatic idempotent Stripe refund is issued.
4. **Idempotent Dual-Path Fulfillment:** Both Stripe webhooks (`/api/orders/webhook/stripe/`) and authenticated client verification (`/api/orders/verify-session/`) funnel through `fulfill_paid_order()` in `backend/orders/services.py`.

---

## 2. End-to-End Checkout & Fulfillment Workflow

```text
[ Client ]                      [ VoltGrid Backend ]                   [ Stripe API ]
    |                                   |                                     |
    | 1. POST /api/orders/checkout/     |                                     |
    |    (Shipping Info)                |                                     |
    |---------------------------------->|                                     |
    |                                   | 2. Validate cart & prices in memory |
    |                                   | 3. stripe.checkout.Session.create   |
    |                                   |------------------------------------>|
    |                                   |<------------------------------------|
    |                                   |    Session URL + session_id         |
    |                                   | 4. Atomic lock & re-validate stock  |
    |                                   |    (Expire session if stock lost)   |
    |                                   |    Create Order (Pending) + Items   |
    | 5. Return { checkout_url }        |                                     |
    |<----------------------------------|                                     |
    |                                                                         |
    | 6. Redirect to Stripe Checkout & submit payment                         |
    |========================================================================>|
    |                                                                         |
    | 7. Redirect to /payment/success?session_id=...                          |
    |<========================================================================|
    |                                   |                                     |
    | 8. (Parallel) Webhook Delivery    | 9. Signature Check + Deduplication  |
    |    checkout.session.completed     |    fulfill_paid_order()             |
    |    ------------------------------>|    - Verify currency & amount_total |
    |                                   |    - Lock all products              |
    |                                   |    - If ALL in stock: deduct stock, |
    |                                   |      status=Paid, clear cart        |
    |                                   |    - If ANY oversold: keep stock &  |
    |                                   |      cart, call stripe.Refund.create|
    |                                   |      -> Refunded / Oversold Needs   |
    |                                   |         Refund (needs_manual_review)|
    |                                   |                                     |
    | 10. POST /api/orders/verify-session/                                    |
    |     { session_id }                |                                     |
    |---------------------------------->| 11. Fallback verification           |
    |<----------------------------------|     200 OK (Paid/Pending) or        |
    |                                         409 Conflict (Refunded/Oversold)|
```

---

## 3. Stripe Sandbox Configuration
- **Mode:** `payment` (`allowed_payment_method_types=['card']`)
- **Supported Currency:** `usd`
- **Official Sandbox Test Cards:**
  - Success: `4242 4242 4242 4242` (any future expiry, any 3-digit CVC, valid ZIP)
  - 3D Secure: `4000 0027 6000 3184`
  - Declined (insufficient funds): `4000 0000 0000 9995`

---

## 4. Idempotent Fulfillment & Oversell Refund (`fulfill_paid_order`)
Located in `backend/orders/services.py`:
- Locks the `Order` row via `Order.objects.select_for_update().filter(stripe_checkout_session_id=session_id).first()`.
- Returns immediately if `order.payment_status` is already `Paid`, `Refunded`, or `Oversold Needs Refund`.
- Verifies `currency.lower() == 'usd'` and `int(amount_total) == expected_cents` (`order.total_amount * 100`).
- Locks all referenced `Product` rows ordered by `id` (`select_for_update().filter(id__in=product_ids).order_by('id')`).
- Checks `product.is_active` and `product.stock >= item.quantity` across **every** line item:
  - **All items available:** Deducts stock for each item, marks `Order.STATUS_PAID`, sets `needs_manual_review = False`, and deletes `CartItem` rows for `order.user`.
  - **Oversold detected:** Leaves all product stock and `CartItem` rows untouched, calls `_handle_oversold_order()`:
    - Calls `stripe.Refund.create(payment_intent=order.stripe_payment_intent_id, idempotency_key=f"oversell-refund-{order.id}")`.
    - On success: sets `payment_status = Order.STATUS_REFUNDED`, saves `stripe_refund_id`, and records the reason in `internal_note`.
    - On `StripeError` / missing `payment_intent_id`: sets `payment_status = Order.STATUS_OVERSOLD_NEEDS_REFUND`, sets `needs_manual_review = True`, and records the error in `internal_note` for Django Admin follow-up.

---

## 5. Webhook Security & Handled Event Types
- **Signature Verification:** `StripeWebhookView` validates `HTTP_STRIPE_SIGNATURE` against `STRIPE_WEBHOOK_SECRET` via `stripe.Webhook.construct_event`.
- **Event Deduplication:** Events are recorded atomically in `ProcessedStripeEvent`; duplicate deliveries return `HTTP 200 OK` (`{"status": "duplicate_ignored"}`).
- **Handled Events:**
  - `checkout.session.completed`: When `payment_status == 'paid'`, calls `fulfill_paid_order(...)` with `amount_total` and `currency`.
  - `checkout.session.expired`: Locks any matching `Pending` order via `select_for_update()` and transitions it to `Order.STATUS_EXPIRED` without touching stock.
  - `checkout.session.async_payment_failed` & `payment_intent.payment_failed`: Locks any matching `Pending` order and transitions it to `Order.STATUS_FAILED` without touching stock.
- **Scheduled Fallback Cleanup:** `python manage.py prune_stale_records --pending-hours 24 --webhook-days 90` cleans up older abandoned `Pending` orders, aged `ProcessedStripeEvent` rows, and expired JWT blacklist tokens.
