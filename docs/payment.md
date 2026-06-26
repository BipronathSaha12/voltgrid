# VoltGrid - Payment Integration & Stripe Fulfillment Specification

## 1. Core Principles of Transactional Integrity
Payment processing handles financial contracts and must strictly guarantee:
1. **Zero Trust for Client Pricing:** The client never sends a `price` or `total` to the server. Prices and inventory lines are derived solely from database snapshots.
2. **Race Condition Prevention:** Stock deduction and reservation employ PostgreSQL row-level locks via `Product.objects.select_for_update()`.
3. **Idempotent Webhook & Session Processing:** Duplicate webhook deliveries or concurrent verification requests MUST NOT double-decrement stock or corrupt payment statuses.
4. **Resilient Dual-Path Fulfillment:** Order fulfillment occurs either via Stripe Webhooks or through client return verification (`/api/orders/verify-session/`). Both funnel into the exact same idempotent domain function: `fulfill_paid_order(session_id)`.

---

## 2. End-to-End Checkout Workflow

```
[ Client ]                      [ VoltGrid Backend ]                   [ Stripe API ]
    |                                   |                                     |
    | 1. POST /api/orders/checkout/     |                                     |
    |    (Shipping Info)                |                                     |
    |---------------------------------->|                                     |
    |                                   | 2. Lock Cart & Products             |
    |                                   |    Validate Stock >= Quantity       |
    |                                   |    Create Order (Pending)           |
    |                                   |    Create OrderItems (Snapshot)     |
    |                                   |                                     |
    |                                   | 3. stripe.checkout.Session.create   |
    |                                   |------------------------------------>|
    |                                   |<------------------------------------|
    |                                   |    Session Created (URL)            |
    |                                   |    Save session_id to Order         |
    | 4. Return { checkout_url }        |                                     |
    |<----------------------------------|                                     |
    |                                                                         |
    | 5. Redirect to Stripe Checkout Page                                     |
    |========================================================================>|
    |                                                                         |
    | 6. User submits payment (Test Card 4242 4242 4242 4242)                |
    |                                                                         |
    | 7. Stripe redirects to                                                  |
    |    /payment/success?session_id=...                                      |
    |<========================================================================|
    |                                   |                                     |
    | 8. (Parallel) Webhook Delivery    | 9. Cryptographic Signature Check    |
    |    checkout.session.completed     |    ProcessedStripeEvent Lookup      |
    |    ------------------------------>|    fulfill_paid_order()             |
    |                                   |    - Check amount_total             |
    |                                   |    - Decrement product stock        |
    |                                   |    - Set status = Paid              |
    |                                   |    - Clear user cart                |
    |                                   |                                     |
    | 10. POST /api/orders/verify-session/                                    |
    |     { session_id }                |                                     |
    |---------------------------------->| 11. Fallback verification           |
    |                                   |     Checks Stripe API & fulfills    |
    |                                   |     if webhook not yet processed    |
    | 12. Return { order, status: Paid }|                                     |
    |<----------------------------------|                                     |
```

---

## 3. Stripe Sandbox Configuration
- **Mode:** `payment`
- **Supported Currency:** `usd`
- **Test Card Details:**
  - Card Number: `4242 4242 4242 4242`
  - Expiry: Any future date (e.g., `12/30`)
  - CVC: Any 3 digits (e.g., `123`)
  - Postal Code: Any valid code (e.g., `90210`)

---

## 4. Idempotent Order Fulfillment Helper (`fulfill_paid_order`)
Located in `backend/orders/services.py`:
```python
@transaction.atomic
def fulfill_paid_order(session_id, payment_intent_id=None, amount_total=None, currency=None):
    """
    Fulfills an order upon confirmed payment.
    Idempotent: If already Paid, returns immediately without modifying stock.
    Validates amount_total (in cents) and currency against the PostgreSQL order snapshot.
    """
    order = Order.objects.select_for_update().filter(stripe_checkout_session_id=session_id).first()
    if not order:
        return None

    if order.payment_status == Order.STATUS_PAID:
        return order  # Already processed

    if currency is not None and currency.lower() != 'usd':
        raise ValueError(f"Unexpected currency '{currency}' for order {order.id}.")

    if amount_total is not None:
        expected_cents = int((order.total_amount * Decimal('100')).to_integral_value())
        if int(amount_total) != expected_cents:
            raise ValueError("Payment amount mismatch.")

    # Decrement stock for each item safely
    for item in order.items.select_related('product').order_by('product_id', 'id'):
        if item.product:
            product = Product.objects.select_for_update().filter(id=item.product.id).first()
            if product:
                product.stock = max(0, product.stock - item.quantity)
                product.save(update_fields=['stock'])

    order.payment_status = Order.STATUS_PAID
    if payment_intent_id:
        order.stripe_payment_intent_id = payment_intent_id
    order.save(update_fields=['payment_status', 'stripe_payment_intent_id', 'updated_at'])

    # Clear user cart
    CartItem.objects.filter(cart__user=order.user).delete()

    return order
```

---

## 5. Webhook Security & Event Types
- **Signature Verification:** All incoming requests to `/api/orders/webhook/stripe/` verify the header `Stripe-Signature` against `STRIPE_WEBHOOK_SECRET` using `stripe.Webhook.construct_event`.
- **Event Deduplication:** Events are tracked in `ProcessedStripeEvent`. If `event.id` already exists, DRF returns `HTTP 200 OK` (`duplicate_ignored`) immediately.
- **Handled Events:**
  - `checkout.session.completed`: Verifies `payment_status == 'paid'`, checks `amount_total` and `currency`, and calls `fulfill_paid_order(...)`.
  - `checkout.session.expired` & `checkout.session.async_payment_failed`: Sets `order.payment_status = 'Failed'` without touching stock.
  - `payment_intent.payment_failed`: Marks order as `Failed` via `stripe_payment_intent_id` or `metadata.order_id`.
