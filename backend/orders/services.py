import logging
from decimal import Decimal
import stripe
from django.conf import settings
from django.db import transaction
from .models import Order
from catalog.models import Product
from cart.models import CartItem

logger = logging.getLogger(__name__)


def _handle_oversold_order(order, insufficient_items):
    """
    Transitions an oversold order to REFUNDED (via Stripe) or OVERSOLD_NEEDS_REFUND
    if the Stripe Refund API call fails or no payment_intent_id is present.
    Never deducts stock and never clears the customer's cart.
    """
    reason_summary = "; ".join(insufficient_items)

    if not order.stripe_payment_intent_id:
        order.payment_status = Order.STATUS_OVERSOLD_NEEDS_REFUND
        order.needs_manual_review = True
        order.internal_note = (
            f"Oversold at payment confirmation ({reason_summary}). "
            "Missing Stripe payment_intent_id; manual refund required."
        )
        logger.error(
            f"fulfill_paid_order: Order {order.id} oversold ({reason_summary}) "
            "with no payment_intent_id; flagged for manual refund."
        )
        return

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        refund = stripe.Refund.create(
            payment_intent=order.stripe_payment_intent_id,
            idempotency_key=f"oversell-refund-{order.id}",
        )
        refund_id = refund.get('id') if isinstance(refund, dict) else getattr(refund, 'id', None)
        order.payment_status = Order.STATUS_REFUNDED
        order.stripe_refund_id = refund_id
        order.needs_manual_review = False
        order.internal_note = (
            f"Oversold at payment confirmation ({reason_summary}). "
            f"Automatic full Stripe refund issued (refund_id={refund_id})."
        )
        logger.warning(
            f"fulfill_paid_order: Order {order.id} oversold ({reason_summary}); "
            f"automatic Stripe refund {refund_id} issued."
        )
    except (stripe.error.StripeError, Exception) as exc:
        order.payment_status = Order.STATUS_OVERSOLD_NEEDS_REFUND
        order.needs_manual_review = True
        order.internal_note = (
            f"Oversold at payment confirmation ({reason_summary}). "
            f"Automatic Stripe refund failed: {exc}"
        )
        logger.error(
            f"fulfill_paid_order: Order {order.id} oversold ({reason_summary}) "
            f"and automatic Stripe refund failed: {exc}"
        )


@transaction.atomic
def fulfill_paid_order(session_id, payment_intent_id=None, amount_total=None, currency=None):
    """
    Fulfills an order upon confirmed payment.
    Atomic and Idempotent:
    - If already Paid, Refunded, or Oversold Needs Refund, returns order immediately.
    - Verifies amount_total (in cents) and currency against order snapshot when provided.
    - Locks all product rows deterministically and checks stock >= quantity for ALL
      line items before deducting any inventory.
    - If any item is oversold, leaves stock and cart untouched and triggers a full
      Stripe refund (or flags OVERSOLD_NEEDS_REFUND on API failure).
    """
    order = Order.objects.select_for_update().filter(stripe_checkout_session_id=session_id).first()
    if not order:
        logger.warning(f"fulfill_paid_order: No order found for session_id {session_id}")
        return None

    if order.payment_status in (
        Order.STATUS_PAID,
        Order.STATUS_REFUNDED,
        Order.STATUS_OVERSOLD_NEEDS_REFUND,
    ):
        logger.info(
            f"fulfill_paid_order: Order {order.id} already processed with status '{order.payment_status}'."
        )
        return order

    if currency is not None and currency.lower() != 'usd':
        logger.error(f"fulfill_paid_order: Currency mismatch for order {order.id}: {currency}")
        raise ValueError(f"Unexpected currency '{currency}' for order {order.id}.")

    if amount_total is not None:
        expected_cents = int((order.total_amount * Decimal('100')).to_integral_value())
        if int(amount_total) != expected_cents:
            logger.error(
                f"fulfill_paid_order: Amount mismatch for order {order.id}. "
                f"Expected {expected_cents} cents, received {amount_total} cents."
            )
            raise ValueError(
                f"Payment amount mismatch: expected {expected_cents}, got {amount_total}."
            )

    if payment_intent_id and not order.stripe_payment_intent_id:
        order.stripe_payment_intent_id = payment_intent_id

    # Lock all referenced products deterministically to prevent deadlocks
    items = list(order.items.select_related('product').order_by('product_id', 'id'))
    product_ids = [item.product_id for item in items if item.product_id]
    locked_products = {
        p.id: p
        for p in Product.objects.select_for_update().filter(id__in=product_ids).order_by('id')
    }

    # Verify sufficient stock for ALL line items before deducting any stock
    insufficient_items = []
    for item in items:
        product = locked_products.get(item.product_id) if item.product_id else None
        if not product or not product.is_active:
            insufficient_items.append(
                f"{item.product_name} (unavailable, requested {item.quantity})"
            )
        elif product.stock < item.quantity:
            insufficient_items.append(
                f"{item.product_name} (requested {item.quantity}, available {product.stock})"
            )

    if insufficient_items:
        _handle_oversold_order(order, insufficient_items)
        order.save(
            update_fields=[
                'payment_status',
                'stripe_payment_intent_id',
                'stripe_refund_id',
                'needs_manual_review',
                'internal_note',
                'updated_at',
            ]
        )
        return order

    # Deduct stock only after all items pass validation
    for item in items:
        product = locked_products[item.product_id]
        product.stock -= item.quantity
        product.save(update_fields=['stock'])

    order.payment_status = Order.STATUS_PAID
    order.needs_manual_review = False
    order.save(
        update_fields=[
            'payment_status',
            'stripe_payment_intent_id',
            'needs_manual_review',
            'updated_at',
        ]
    )

    # Clear user's shopping cart items only after confirmed fulfillment
    CartItem.objects.filter(cart__user=order.user).delete()
    logger.info(f"fulfill_paid_order: Order {order.id} fulfilled successfully. Cart cleared.")

    return order
