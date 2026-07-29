import logging
from decimal import Decimal
from django.db import transaction
from .models import Order
from catalog.models import Product
from cart.models import CartItem

logger = logging.getLogger(__name__)


@transaction.atomic
def fulfill_paid_order(session_id, payment_intent_id=None, amount_total=None, currency=None):
    """
    Fulfills an order upon confirmed payment.
    Atomic and Idempotent:
    - If already Paid, returns order immediately without modifying stock.
    - Verifies amount_total (in cents) and currency against order snapshot when provided.
    - Decrements stock under row-level locks, marks Order as Paid, records
      payment_intent_id, and empties the user's cart.
    """
    order = Order.objects.select_for_update().filter(stripe_checkout_session_id=session_id).first()
    if not order:
        logger.warning(f"fulfill_paid_order: No order found for session_id {session_id}")
        return None

    if order.payment_status == Order.STATUS_PAID:
        logger.info(f"fulfill_paid_order: Order {order.id} is already marked as PAID.")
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

    # Decrement stock for each item using deterministic ordering to avoid lock deadlocks
    items = list(order.items.select_related('product').order_by('product_id', 'id'))
    for item in items:
        if item.product:
            product = Product.objects.select_for_update().filter(id=item.product.id).first()
            if product:
                if product.stock < item.quantity:
                    logger.warning(
                        f"Stock underflow for product {product.id} during order {order.id}. "
                        f"Available: {product.stock}, required: {item.quantity}."
                    )
                    product.stock = 0
                else:
                    product.stock -= item.quantity
                product.save(update_fields=['stock'])

    order.payment_status = Order.STATUS_PAID
    if payment_intent_id:
        order.stripe_payment_intent_id = payment_intent_id
    order.save(update_fields=['payment_status', 'stripe_payment_intent_id', 'updated_at'])

    # Clear user's shopping cart items
    CartItem.objects.filter(cart__user=order.user).delete()
    logger.info(f"fulfill_paid_order: Order {order.id} fulfilled successfully. Cart cleared.")

    return order
