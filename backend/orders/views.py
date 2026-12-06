import uuid
import logging
from decimal import Decimal
import stripe
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import views, generics, status, permissions
from rest_framework.response import Response

from .models import Order, OrderItem, ProcessedStripeEvent
from .serializers import OrderSerializer, CheckoutRequestSerializer
from .services import fulfill_paid_order
from cart.models import Cart
from catalog.models import Product

logger = logging.getLogger(__name__)


def _is_placeholder_key(secret_key):
    if not secret_key:
        return True
    lowered = secret_key.lower()
    return 'placeholder' in lowered or 'sample' in lowered


def is_stripe_simulation_allowed():
    """
    Permits local simulated Stripe sessions ONLY when DEBUG is enabled AND
    either STRIPE_ALLOW_SIMULATION=True or placeholder keys are configured.
    Strictly disabled in production (DEBUG=False).
    """
    if not settings.DEBUG:
        return False
    if getattr(settings, 'STRIPE_ALLOW_SIMULATION', False):
        return True
    return _is_placeholder_key(settings.STRIPE_SECRET_KEY)


class CheckoutView(views.APIView):
    """
    Creates a Pending Order from user's cart, calculates exact database-backed prices,
    and returns a Stripe Checkout session redirect URL.
    """
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'checkout'

    def post(self, request):
        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        shipping_data = serializer.validated_data

        cart = Cart.objects.filter(user=request.user).first()
        if not cart or not cart.items.exists():
            return Response(
                {"detail": "Your cart is empty. Add products to cart before checkout."},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart_items = list(cart.items.select_related('product').order_by('product_id'))

        # Validate live catalog state and build totals in memory before network I/O
        total_amount = Decimal('0.00')
        line_items_data = []

        for item in cart_items:
            product = item.product
            if not product or not product.is_active:
                return Response(
                    {"detail": "Product in cart is no longer available."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if product.stock == 0:
                return Response(
                    {"detail": f"Product '{product.name}' is out of stock."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if product.stock < item.quantity:
                return Response(
                    {"detail": f"Insufficient stock for '{product.name}'. Requested: {item.quantity}, available: {product.stock}."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            line_subtotal = product.price * item.quantity
            total_amount += line_subtotal

            line_items_data.append({
                'product_id': product.id,
                'product_name': product.name,
                'unit_price': product.price,
                'quantity': item.quantity,
                'description': product.description,
                'image_url': request.build_absolute_uri(product.image.url) if product.image else None,
            })

        # Build Stripe line items & execute external Stripe API OUTSIDE DB row locks
        order_id = uuid.uuid4()
        stripe_line_items = []
        for ld in line_items_data:
            item_payload = {
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': ld['product_name'],
                        'description': (ld['description'][:200] if ld['description'] else ld['product_name']),
                    },
                    'unit_amount': int((ld['unit_price'] * Decimal('100')).to_integral_value()),
                },
                'quantity': ld['quantity'],
            }
            if ld['image_url'] and ld['image_url'].startswith('https://'):
                item_payload['price_data']['product_data']['images'] = [ld['image_url']]
            stripe_line_items.append(item_payload)

        stripe.api_key = settings.STRIPE_SECRET_KEY
        frontend_url = settings.FRONTEND_URL.rstrip('/')
        success_url = f"{frontend_url}/payment/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{frontend_url}/payment/cancel?order_id={order_id}"

        session_id = None
        checkout_url = None

        if is_stripe_simulation_allowed() and _is_placeholder_key(settings.STRIPE_SECRET_KEY):
            logger.info(f"Simulated sandbox session generated for Order {order_id} (DEBUG=True).")
            session_id = f"cs_test_mock_{uuid.uuid4().hex}"
            checkout_url = f"{frontend_url}/payment/success?session_id={session_id}&simulated=true"
        else:
            try:
                session = stripe.checkout.Session.create(
                    allowed_payment_method_types=['card'],
                    mode='payment',
                    line_items=stripe_line_items,
                    success_url=success_url,
                    cancel_url=cancel_url,
                    client_reference_id=str(order_id),
                    customer_email=request.user.email or None,
                    metadata={
                        'order_id': str(order_id),
                        'user_id': str(request.user.id),
                    },
                    payment_intent_data={
                        'metadata': {
                            'order_id': str(order_id),
                            'user_id': str(request.user.id),
                        }
                    },
                )
                session_id = session.id
                checkout_url = session.url
            except Exception as e:
                logger.error(f"Stripe Checkout Session creation failed for Order {order_id}: {e}")
                if is_stripe_simulation_allowed():
                    session_id = f"cs_test_mock_{uuid.uuid4().hex}"
                    checkout_url = f"{frontend_url}/payment/success?session_id={session_id}&simulated=true"
                else:
                    return Response(
                        {"detail": "Payment gateway temporarily unavailable. Please try again."},
                        status=status.HTTP_502_BAD_GATEWAY
                    )

        # Short atomic DB transaction after external Stripe I/O completes
        with transaction.atomic():
            product_ids = [ld['product_id'] for ld in line_items_data]
            locked_products = {
                p.id: p
                for p in Product.objects.select_for_update().filter(id__in=product_ids, is_active=True).order_by('id')
            }

            for ld in line_items_data:
                locked_product = locked_products.get(ld['product_id'])
                if not locked_product or locked_product.stock < ld['quantity']:
                    if session_id and not str(session_id).startswith('cs_test_mock_'):
                        try:
                            stripe.checkout.Session.expire(session_id)
                        except Exception:
                            pass
                    return Response(
                        {"detail": f"Inventory changed while preparing checkout for '{ld['product_name']}'. Please review your cart."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            order = Order.objects.create(
                id=order_id,
                user=request.user,
                full_name=shipping_data['full_name'],
                address=shipping_data['address'],
                city=shipping_data['city'],
                postal_code=shipping_data['postal_code'],
                phone=shipping_data['phone'],
                total_amount=total_amount,
                payment_status=Order.STATUS_PENDING,
                stripe_checkout_session_id=session_id,
            )

            OrderItem.objects.bulk_create([
                OrderItem(
                    order=order,
                    product=locked_products[ld['product_id']],
                    product_name=ld['product_name'],
                    unit_price=ld['unit_price'],
                    quantity=ld['quantity'],
                )
                for ld in line_items_data
            ])

        return Response({
            "order_id": str(order.id),
            "session_id": session_id,
            "checkout_url": checkout_url,
            "total_amount": str(order.total_amount),
        }, status=status.HTTP_201_CREATED)


class StripeWebhookView(views.APIView):
    """
    Receives and cryptographically verifies incoming Stripe webhook events.
    Applies idempotent order fulfillment or cancellation.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        webhook_secret = settings.STRIPE_WEBHOOK_SECRET

        if not webhook_secret:
            logger.error("STRIPE_WEBHOOK_SECRET is not configured.")
            return Response({"error": "Webhook secret unconfigured."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        try:
            event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
        except ValueError as e:
            logger.warning(f"Invalid webhook payload: {e}")
            return Response({"error": "Invalid payload."}, status=status.HTTP_400_BAD_REQUEST)
        except stripe.error.SignatureVerificationError as e:
            logger.warning(f"Invalid webhook signature: {e}")
            return Response({"error": "Invalid signature."}, status=status.HTTP_400_BAD_REQUEST)

        event_dict = event.to_dict() if hasattr(event, 'to_dict') else dict(event)
        event_id = event_dict['id']
        event_type = event_dict['type']

        # Idempotency check: Reject duplicate events
        if ProcessedStripeEvent.objects.filter(event_id=event_id).exists():
            logger.info(f"Stripe event {event_id} already processed. Skipping.")
            return Response({"status": "duplicate_ignored"}, status=status.HTTP_200_OK)

        with transaction.atomic():
            _, created = ProcessedStripeEvent.objects.get_or_create(
                event_id=event_id,
                defaults={'event_type': event_type}
            )
            if not created:
                return Response({"status": "duplicate_ignored"}, status=status.HTTP_200_OK)

            obj = event_dict.get('data', {}).get('object', {})

            if event_type == 'checkout.session.completed':
                session_id = obj.get('id')
                payment_intent = obj.get('payment_intent')
                payment_status = obj.get('payment_status')
                amount_total = obj.get('amount_total')
                currency = obj.get('currency')

                if payment_status == 'paid':
                    try:
                        fulfill_paid_order(
                            session_id,
                            payment_intent_id=payment_intent,
                            amount_total=amount_total,
                            currency=currency
                        )
                    except ValueError as exc:
                        logger.error(f"Fulfillment validation failed for event {event_id}: {exc}")
                        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

            elif event_type in [
                'checkout.session.expired',
                'checkout.session.async_payment_failed',
                'payment_intent.payment_failed',
            ]:
                metadata = obj.get('metadata') or {}
                order = None

                if event_type.startswith('checkout.session.'):
                    session_id = obj.get('id')
                    if session_id:
                        order = Order.objects.select_for_update().filter(
                            stripe_checkout_session_id=session_id
                        ).first()
                else:
                    payment_intent_id = obj.get('id')
                    if payment_intent_id:
                        order = Order.objects.select_for_update().filter(
                            stripe_payment_intent_id=payment_intent_id
                        ).first()

                if not order and metadata.get('order_id'):
                    order = Order.objects.select_for_update().filter(
                        id=metadata['order_id']
                    ).first()

                if order and order.payment_status == Order.STATUS_PENDING:
                    if event_type == 'checkout.session.expired':
                        order.payment_status = Order.STATUS_EXPIRED
                        order.save(update_fields=['payment_status', 'updated_at'])
                        logger.info(f"Order {order.id} marked as EXPIRED due to {event_type}.")
                    else:
                        order.payment_status = Order.STATUS_FAILED
                        order.save(update_fields=['payment_status', 'updated_at'])
                        logger.info(f"Order {order.id} marked as FAILED due to {event_type}.")

        return Response({"status": "success"}, status=status.HTTP_200_OK)


class VerifySessionView(views.APIView):
    """
    Called by frontend on /payment/success to verify session status with Stripe
    and ensure order fulfillment if webhook has not arrived yet.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        session_id = request.data.get('session_id')
        if not session_id:
            return Response({"detail": "session_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        order = get_object_or_404(Order, stripe_checkout_session_id=session_id, user=request.user)

        if order.payment_status == Order.STATUS_PAID:
            return Response({
                "detail": "Order verified as Paid.",
                "order": OrderSerializer(order).data
            }, status=status.HTTP_200_OK)

        if order.payment_status in (
            Order.STATUS_REFUNDED,
            Order.STATUS_OVERSOLD_NEEDS_REFUND,
        ):
            detail = (
                "An item went out of stock during payment; a full Stripe refund has been issued."
                if order.payment_status == Order.STATUS_REFUNDED
                else "An item went out of stock during payment; your order has been flagged for an immediate manual refund."
            )
            return Response({
                "detail": detail,
                "order": OrderSerializer(order).data,
            }, status=status.HTTP_409_CONFLICT)

        is_paid = False
        payment_intent_id = None
        amount_total = None
        currency = None

        if session_id.startswith("cs_test_mock_") and is_stripe_simulation_allowed():
            is_paid = True
            payment_intent_id = f"pi_mock_{uuid.uuid4().hex}"
            amount_total = int((order.total_amount * Decimal('100')).to_integral_value())
            currency = 'usd'
        else:
            stripe.api_key = settings.STRIPE_SECRET_KEY
            try:
                session = stripe.checkout.Session.retrieve(session_id)
                if session.payment_status == 'paid':
                    is_paid = True
                    payment_intent_id = session.payment_intent
                    amount_total = getattr(session, 'amount_total', None)
                    currency = getattr(session, 'currency', None)
            except Exception as e:
                logger.error(f"Error retrieving Stripe session {session_id}: {e}")
                return Response(
                    {"detail": "Unable to verify payment session with Stripe."},
                    status=status.HTTP_502_BAD_GATEWAY
                )

        if is_paid:
            try:
                fulfill_paid_order(
                    session_id,
                    payment_intent_id=payment_intent_id,
                    amount_total=amount_total,
                    currency=currency
                )
            except ValueError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

            order.refresh_from_db()
            if order.payment_status in (
                Order.STATUS_REFUNDED,
                Order.STATUS_OVERSOLD_NEEDS_REFUND,
            ):
                detail = (
                    "An item went out of stock during payment; a full Stripe refund has been issued."
                    if order.payment_status == Order.STATUS_REFUNDED
                    else "An item went out of stock during payment; your order has been flagged for an immediate manual refund."
                )
                return Response({
                    "detail": detail,
                    "order": OrderSerializer(order).data,
                }, status=status.HTTP_409_CONFLICT)

            return Response({
                "detail": "Order payment verified and fulfilled.",
                "order": OrderSerializer(order).data
            }, status=status.HTTP_200_OK)

        return Response({
            "detail": "Payment not yet confirmed by Stripe.",
            "order": OrderSerializer(order).data
        }, status=status.HTTP_200_OK)


class CancelOrderView(views.APIView):
    """
    Allows a customer to cancel their pending order without decrementing stock.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(Order, id=pk, user=request.user)
        if order.payment_status == Order.STATUS_PENDING:
            order.payment_status = Order.STATUS_FAILED
            order.save(update_fields=['payment_status', 'updated_at'])
            return Response({
                "detail": "Order has been cancelled.",
                "order": OrderSerializer(order).data
            }, status=status.HTTP_200_OK)

        return Response({
            "detail": f"Order cannot be cancelled because status is '{order.payment_status}'."
        }, status=status.HTTP_400_BAD_REQUEST)


class OrderListView(generics.ListAPIView):
    """
    Lists customer's orders strictly scoped to request.user.
    """
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related('items__product').order_by('-created_at')


class OrderDetailView(generics.RetrieveAPIView):
    """
    Retrieves a single order snapshot strictly scoped to request.user (IDOR protected).
    """
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'pk'

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related('items__product')


class RecordSlipDownloadView(views.APIView):
    """
    Records when the customer downloads their official payment slip for a paid order.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(
            Order.objects.prefetch_related('items__product'),
            id=pk,
            user=request.user,
        )
        if order.payment_status != Order.STATUS_PAID:
            return Response(
                {"detail": "Payment slip download can only be recorded for paid orders."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.receipt_downloaded_at = timezone.now()
        order.save(update_fields=['receipt_downloaded_at', 'updated_at'])
        return Response(
            {
                "detail": "Payment slip download recorded.",
                "order": OrderSerializer(order).data,
            },
            status=status.HTTP_200_OK,
        )
